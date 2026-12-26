"""Приёмка FT2232HL и интерфейсов отладки по рабочей схеме и меди KiCad."""
import csv
import gzip
import math
import tempfile
import uuid
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_root import HW, PROJECT, get, load
from validate_debug import PORTS, geometry
from validate_fifo import name, uid, table, connected, drill_review
from validate_fifo_timing import contacts
from validate_ulpi import preserve_ulpi

DATA = PROJECT / 'docs/validation/ft2232'
USB = '/10_USB/FTDI_'
G, P3, CORE = 'GND', '+3V3_P3', USB+'1V8_CORE'
DEBUG = {p[0] for p in PORTS}
XTAL = ('ABM8-12.000MHZ-12-B1U-T', 'Abracon_ABM8_3225', 'ABM8')
PARTS = {'U59': ('93LC46B-I/SN','Microchip_SN_SOIC8_150mil','93LC46B'),
         'R125': ('2.2k 1%','R_0402_1005Metric','R'),
         **{r: ('18pF C0G','C_0402_1005Metric','C') for r in ('C344','C345')}}


def contract(items, nets):
    """Точный переход от активного генератора и трёх NC по XML."""
    check(items['Y3'][0] == 'SiT8008BI-12-33E-12.000000', 'Исходный Y3')
    for r,(value,fp,sym) in {'Y3':XTAL, **PARTS}.items():
        code = str(uuid.uuid5(uuid.NAMESPACE_URL,'RPU-1/FTDI/'+r))
        tail = items['Y3'][4:] if r=='Y3' else ((code,), ())
        items[r] = (value, 'RPU_USB:'+fp, 'RPU_USB', sym, *tail)
    passive = (None,'passive')
    for i,func in [(62,'EECLK'),(63,'EECS'),(3,'OSCO')]:
        check(nets.pop(f'unconnected-(U4-{func}-Pad{i})')[1] ==
              {f'U4.{i}':(func,'output+no_connect')},func)
    for i in [6,7]:
        nets[f'unconnected-(U59-NC-Pad{i})'] = ('Default',{f'U59.{i}':('NC','passive+no_connect')})
    for i in [1,4]:
        nets[P3][1].pop('Y3.'+str(i))
    nets[P3][1]['U59.8'] = ('VCC','power_in')
    nets[G][1].update({**dict.fromkeys(['C344.2','C345.2','Y3.2','Y3.4'],passive),
                        'U59.5':('VSS','power_in')})
    nets[USB+'EECLK'] = ('Default',{'U4.62':('EECLK','output'),'U59.2':('CLK','input')})
    nets[USB+'EECS'] = ('Default',{'U4.63':('EECS','output'),'U59.1':('CS','input')})
    nets[USB+'EEDATA'][1].pop('R115.2')
    nets[USB+'EEDATA'][1].update({'U59.3':('DI','input'),'R125.1':passive})
    nets[USB+'EEDO'] = ('Default',{'U59.4':('DO','tri_state'),'R115.2':passive,'R125.2':passive})
    nets[USB+'REF_12M'][1].pop('Y3.3')
    nets[USB+'REF_12M'][1].update({'C344.1':passive,'Y3.1':passive})
    nets[USB+'XO'] = ('Default',{'U4.3':('OSCO','output'),'C345.1':passive,'Y3.3':passive})


def preserve(native, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old, before = load(path), k.LoadBoard(str(path))
        prior = preserve_ulpi(old, before, out)
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(
        gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())), 'Правила до U4')
    for key in ('general','setup','layers','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(old,key)==get(native,key),key)
    # При замене NC меняются числовые коды. Сравнение по исправным парам код-имя.
    def items(src,kind):
        import copy
        from sexpr import walk
        names = {n[1]:n[2] for n in get(src,'net')}
        result = {}
        for v in get(src,kind):
            e = copy.deepcopy([x for x in v if not isinstance(x,list) or x[0]!='filled_polygon'])
            for t in walk(e):
                if t[0]=='net':
                    t[1]=names[t[1]]
                    check(len(t)==2 or t[1]==t[2], 'Код цепи')
            key = get(e,'uuid')[0][1]
            check(key not in result, 'Повтор UUID')
            result[key] = e
        return result

    zones = items(native,'zone')
    for key,row in items(old,'zone').items():
        check(zones.pop(key)==row, 'Контур '+key)
    check({get(z,'name')[0][1] for z in zones.values()} ==
          {'Fanout-FTDI','FT2232-VCORE-L6'} | {f'FTDI-via-{i}' for i in range(1,47)}, 'Области U4')
    fp = items(native,'footprint')
    moves = {'C115','C323','C324','C327','C335','R115','R541','Y3','U4'}
    for key, row in items(old,'footprint').items():
        new = fp.pop(key)
        ref = get(row,'property')[0][2]
        if ref not in moves:
            check(row==new,ref)
            continue
        check(get(row,'path')==get(new,'path'),ref)
        check(ref=='Y3' or row[1]==new[1],ref)
        def pins(t):
            return {get(p,'uuid')[0][1]:(p[1],get(p,'net')[0][1]) for p in get(t,'pad')}
        a,b = pins(row),pins(new)
        check(a.keys()==b.keys(),ref)
        for i,(pin,n) in a.items():
            dest = {'U4.62':USB+'EECLK','U4.63':USB+'EECS','U4.3':USB+'XO',
                    'Y3.1':USB+'REF_12M','Y3.3':USB+'XO','Y3.4':G,'R115.2':USB+'EEDO'}
            check(b[i]==(pin,dest.get(ref+'.'+pin,n)),ref+'.'+pin)
    check({get(v,'property')[0][2] for v in fp.values()}==PARTS.keys(),'Новые позиции')
    removed = set((DATA/'removed-uuids.txt').read_text().split())
    check(len(removed)==39, 'Список замен U4')
    previous = set()
    for kind,count in [('via',1536),('segment',6377)]:
        a,b = items(old,kind),items(native,kind)
        check(len(a)==count,kind)
        previous.update(a)
        for i,v in a.items():
            if i in removed:
                check(i not in b, i)
                removed.remove(i)
            else:
                check(v==b.get(i), 'Изменена медь '+i)
        allowed = {G,P3,CORE,'+3V3_CONFIG','+3V3_MIO','+1V0_PS','FIFO_BE_3','DDR_VREF','DDR_VRN',
                   'USB_ULPI_DIR','USB_ULPI_NXT'} | DEBUG
        for key in b.keys()-a.keys():
            n = get(b[key],'net')[0][1]
            check(n in allowed or n.startswith((USB,'DBG_','Net-(U51-','Net-(U52-')), n)
    check(not removed, 'Состав замен')
    remaining = set(map(uid,board.GetTracks()))
    check(all(i not in remaining for z,i in contacts(before)-contacts(board)), 'Потерян контакт полигона')
    check(before.GetConnectivity().GetUnconnectedCount(False)==497 and
          board.GetConnectivity().GetUnconnectedCount(False)==422,'Баланс связности U4')
    dfm(board, out, previous)
    print('PASS — все исходные UUID компонентов, контуры зон и медь вне 39 замен сохранены.')
    return prior


def dfm(board, out, previous, stage='ft2232', expected=111):
    holes = [t for t in board.GetTracks() if isinstance(t,k.PCB_VIA) and uid(t) not in previous]
    check(len(holes)==expected and all(t.GetDrillValue()==200000 and t.GetWidth(k.F_Cu)==404000
                                 for t in holes),'Тип перехода '+stage)
    drill_review(board,out,previous)
    csv_path = out/f'{stage}-drill-review.csv'
    csv_path.write_bytes((out/'drill-review.csv').read_bytes())
    with csv_path.open() as stream:
        gaps = [float(r['gap_mm']) for r in csv.DictReader(stream)]
    planes = []
    for z in board.Zones():
        if z.GetIsRuleArea():
            continue
        shape = z.GetFilledPolysList(z.GetFirstLayer())
        check(z.IsFilled() and shape.OutlineCount()==1,z.GetZoneName())
        for t in holes:
            if t.GetNetname()==z.GetNetname() or not shape.Collide(t.GetPosition(),500000):
                continue
            gap = (math.sqrt(shape.SquaredDistance(t.GetPosition()))-100000)/1e6
            planes.append((round(gap,6),z.GetZoneName(),t.GetNetname(),*k.ToMM(t.GetPosition())))
    table(out/f'{stage}-plane-drills.csv','gap_mm zone via_net via_x via_y',sorted(planes))
    check(min(gaps+[p[0] for p in planes]) >= .2032, 'Сверление до внутренней меди менее 8 mil')
    print(f'OPEN — PCBWay. Новых пар сверление–полигон менее 10 mil {sum(p[0]<.254 for p in planes)}, '
          f'минимум {min(planes)[0]} мм.')


def verify(board,out,amd):
    from validate_flyby import plane_anchors
    refs = {'U4','U51','U52','U59','Y3','J1','J2','R113','R114','R115','R125','C335',
            'C344','C345'} | {f'JP{i}' for i in range(2,8)} | {f'R{i}' for i in range(620,640)}
    refs |= {f'C{i}' for i in [*range(321,333),*range(920,924)]}
    for ref, (val, fp, sym) in {'Y3':XTAL,**PARTS}.items():
        f=board.FindFootprintByReference(ref)
        check(f.GetValue()==val and f.GetFPIDAsString()=='RPU_USB:'+fp and not f.IsDNP(),ref)
    geometry('RPU_USB:'+XTAL[1],{i:(x,y,1.3,1.05) for i,(x,y) in enumerate(
        [(-1.15,.875),(1.15,.875),(1.15,-.875),(-1.15,-.875)],1)})
    geometry('RPU_USB:'+PARTS['U59'][1],{i:(-2.7 if i<=4 else 2.7,round(1.27*(min(i,9-i)-2.5),3),
                                      1.55,.6) for i in range(1,9)})
    pads,tracks = defaultdict(list),defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    zones = {z.GetZoneName():z for z in board.Zones()}
    rails = {G:'GND-L2',P3:'P3-DBG-L3',CORE:'FT2232-VCORE-L6',
             '+3V3_MIO':'Zynq-MIO-L3','+3V3_CONFIG':'Zynq-Config-L3'}
    def inside(p):
        return p.GetParentFootprint().GetReference() in refs
    rows = []
    for n,z in rails.items():
        anchors = plane_anchors(board,zones[z],tracks[n])
        for p in filter(inside,pads[n]):
            check(connected(board,p)&anchors,'Питание '+name(p))
            rows.append((n,name(p),z))
    table(out/'ft2232-supply.csv','net pad plane',sorted(rows))
    check(set(map(name,pads[CORE]))==set('U4.49 U4.12 U4.37 U4.64 C321.1 C322.1 C323.1 C324.1'.split()),CORE)
    signals = {n for n,pp in pads.items() if not n.startswith('unconnected-') and any(map(inside,pp))}
    signals -= set(rails) | {USB+'RESET_N','/10_USB/USB_FTDI_DP','/10_USB/USB_FTDI_DM'}
    rows,surface,first = [],set(),{}
    for n in sorted(signals):
        check(tracks[n] and connected(board,pads[n][0])==set(map(uid,pads[n]+tracks[n])),n)
        holes = [k.ToMM(t.GetPosition()) for t in tracks[n] if isinstance(t,k.PCB_VIA)]
        seg = [t for t in tracks[n] if not isinstance(t,k.PCB_VIA)]
        if not holes:
            surface.add(n)
        if n in [USB+'REF',USB+'REF_12M',USB+'XO']:
            check(not holes and all(t.GetLayer()==k.F_Cu for t in seg),n)
        if n in DEBUG:
            ball,func = next(p[1:3] for p in PORTS if p[0]==n)
            check(all(pkg[ball]==func for pkg in amd.values()),ball)
            check(any(name(p)=='U1.'+ball for p in pads[n]),n)
            pos = k.ToMM(board.FindFootprintByReference('U1').FindPadByNumber(ball).GetPosition())
            by_start = {k.ToMM(t.GetStart()):k.ToMM(t.GetEnd()) for t in seg if t.GetLayer()==k.F_Cu}
            while pos not in holes:
                pos = by_start.pop(pos)
            first[n] = pos
        rows.append((n,' '.join(sorted(map(name,pads[n]))),len(holes),round(sum(t.GetLength() for t in seg)/1e6,5)))
    table(out/'ft2232.csv','net pads vias copper_mm',rows)
    print(f'PASS — U4. Цепей сигналов {len(signals)}, шесть общих выводов обеих CLG400, питание и земля.')
    return signals | {CORE}, surface, first
