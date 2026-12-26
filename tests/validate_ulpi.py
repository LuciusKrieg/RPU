"""Приёмка USB3320 на рабочей PCB. Запускается из validate_fanout.py."""
import csv
import gzip
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_root import HW, PROJECT, get, load
from validate_fifo import name, uid, table, connected, drill_review
from validate_fifo_timing import contacts, preserve_timing
from fifo_model import STACKS, depths, routes_by_layer

DATA = PROJECT / 'docs/validation/ulpi'
USB = '/10_USB/PHY_'
CLK, RESET = 'USB_ULPI_CLK', 'USB_PHY_RESET_B'
G, V18, IO, P2, VUSB = 'GND', '+1V8_AUX', '+3V3_MIO', '+5V_P2', '+3V3_USB'
LDO, BIAS, REF, SENSE = [USB + n for n in ('3V3_LDO', 'RBIAS', 'REF_12M', 'VBUS_SENSE')]
# UG585, USB ULPI Signals on MIO. USB0, номер MIO → (сигнал, шар, вывод USB3320).
MIO = {
    28: ('D[4]', 'C16', 7), 29: ('DIR', 'C13', 31), 30: ('STP', 'C15', 29),
    31: ('NXT', 'E16', 2), 32: ('D[0]', 'A14', 3), 33: ('D[1]', 'D15', 4),
    34: ('D[2]', 'A12', 5), 35: ('D[3]', 'F12', 6), 36: ('CLK', 'A11', 1),
    37: ('D[5]', 'A10', 9), 38: ('D[6]', 'E13', 10), 39: ('D[7]', 'C18', 13),
    52: ('RESET_B', 'C10', 27),
}
BUS = {RESET if i == 52 else 'USB_ULPI_' + s: (i, ball, pin) for i, (s, ball, pin) in MIO.items()}
MOVES = {'R110': (159.84,132.42,0), 'R111': (159.89,133.385,180), 'R112': (156.15,132.4,180),
         'C317': (160.4,134.98,-90), 'C318': (155.88,130.17,0),
         'C319': (153.96,130.17,180), 'C320': (151.51,131.045,180)}
DP, DM = '/10_USB/USB_ZYNQ_DP', '/10_USB/USB_ZYNQ_DM'
DROPS = {
    'via': {G: [(139.2,121.5),(156.15,137.75)], P2: [(157.49,129.7),(159.08,134.1)]},
    'segment': {
        G: [(139.6,121.1),(155.48,137.75),(153.52,130.25),(156.48,130.25),(160.55,133.22),(160.97,133.22)],
        IO: [(154.9,137.37),(154.52,137.75)],
        V18: [(154.9,131.5625),(155.9,131.5625),(154.9,130.67),(155.9,130.95),
              (154.48,130.25),(154.48,130.25),(155.52,130.57)],
        P2: [(157.49,130.25),(158.0875,133.75),(158.73,133.75),(159.08,134.1),(160.47,134.1)],
        DM: [(158.0875,134.75)], DP: [(158.0875,135.25)],
        SENSE: [(158.0875,133.25),(158.67,133.25),(158.88,133.04),(158.88,130.62)]}}
ADDED = {'via': {G:9, P2:1, LDO:1, 'MIO':24},
         'segment': {G:15, DP:1, DM:1, P2:6, IO:4, V18:7, LDO:8, SENSE:2, BIAS:3, REF:5, 'MIO':246}}


def package(src, dst):
    """Microchip DS00001792F, рис. 9-1. Проверяем каждую площадку, библиотеку и плату."""
    library = load(HW/'libraries/footprints/RPU_USB.pretty'/f"{src[1].split(':')[1]}.kicad_mod")
    def rest(fp):
        return [v for v in fp if not isinstance(v,list) or v[0] not in ('descr','pad')]
    check(rest(src)==rest(dst),'Изменён U6 вне площадок')
    lib = {p[1]:p for p in get(library,'pad') if p[1]}
    check(set(lib)==set(map(str,range(1,34))),'Состав библиотеки U6')
    for p,q in zip(get(src,'pad'),get(dst,'pad'),strict=True):
        if p[1] in ('','33'):
            check(p==q,'FLAG или трафарет U6')
            continue
        def unchanged(t):
            return [v for v in t if not isinstance(v,list) or v[0] not in ('at','size','solder_paste_margin_ratio')]
        check(unchanged(p)==unchanged(q),f'U6.{p[1]}')
        pos = [float(x) for x in get(p,'at')[0][1:]]
        i = next(i for i,v in enumerate(pos) if abs(v)==2.4375)
        pos[i] = math.copysign(2.4,pos[i])
        size = [.25,.25]
        size[i] = .72
        for pad in (q,lib[p[1]]):
            check([float(x) for x in get(pad,'at')[0][1:]]==pos and
                  [float(x) for x in get(pad,'size')[0][1:]]==size and
                  get(pad,'solder_paste_margin_ratio')[0][1]=='-0.04',f'U6.{p[1]}')
    print('PASS — 32 площадки U6 по рис. 9-1, FLAG, нумерация, UUID и цепи сохранены.')


def preserve_ulpi(now, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old, before = load(path), k.LoadBoard(str(path))
        prior = preserve_timing(old, before, out)
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(
        gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())), 'Потеряны правила до ULPI')
    for key in ('net','general','setup','layers','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(now,key) == get(old,key), key)

    def objects(root,kind):
        entries = get(root,kind)
        items = {get(t,'uuid')[0][1]:t for t in entries}
        check(len(items)==len(entries), 'UUID '+kind)
        return items

    def outline(z):
        return [v for v in z if not (isinstance(v,list) and v[0]=='filled_polygon')]

    zones = objects(now,'zone')
    for key,z in objects(old,'zone').items():
        check(outline(z)==outline(zones.pop(key)),get(z,'name'))
    check({get(z,'name')[0][1] for z in zones.values()} ==
          {f'ULPI-GND-{i}' for i in range(1,10)}, 'Области антипадов GND')
    nets = {n[1]:n[2] for n in get(now,'net')}
    src, dst = objects(old,'footprint'), objects(now,'footprint')
    check(len(src)==630 and src.keys()==dst.keys(), 'Состав платы ULPI')
    for key,fp in src.items():
        ref = get(fp,'property')[0][2]
        new = dst[key]
        if ref=='U6':
            package(fp,new)
            continue
        if ref not in MOVES:
            check(fp==new,ref)
            continue
        f = board.FindFootprintByReference(ref)
        check((*k.ToMM(f.GetPosition()),f.GetOrientationDegrees())==MOVES[ref] and
              f.IsFlipped()==(ref=='R112') and fp[1]==new[1] and get(fp,'path')==get(new,'path'),ref)
        props = {p[1]:p[2] for p in get(fp,'property')}
        if ref=='R112':
            check(props['Value']=='10k',ref)
            props['Value']='1k 1%'
        check(props=={p[1]:p[2] for p in get(new,'property')},ref)
        a,b = objects(fp,'pad'), objects(new,'pad')
        check(a.keys()==b.keys(),ref)
        for ident,p in a.items():
            q = b[ident]
            n = nets[get(p,'net')[0][1]]
            if ref=='R112' and p[1]=='1':
                check(n==IO,ref)
                n=G
            check(p[1:4]==q[1:4] and get(p,'size')==get(q,'size') and
                  n==nets[get(q,'net')[0][1]],ref+'.'+p[1])

    previous = set()
    for kind,count in [('via',1505),('segment',6105)]:
        a,b = objects(old,kind), objects(now,kind)
        check(len(a)==count,kind)
        previous.update(a)
        removed = Counter((n,p) for n,pts in DROPS[kind].items() for p in pts)
        for key,t in a.items():
            if key in b:
                check(t==b.pop(key),'Изменена медь '+key)
                continue
            pt = tuple(map(float,get(t,'start' if kind=='segment' else 'at')[0][1:3]))
            n = nets[get(t,'net')[0][1]]
            check(removed[n,pt]>0,'Удалена медь '+key)
            removed[n,pt]-=1
        added = [nets[get(t,'net')[0][1]] for t in b.values()]
        total = Counter('MIO' if n in BUS else n for n in added)
        check(not any(removed.values()) and total==ADDED[kind],f'{kind} {total}')
    # Сдвиг центра площадки на 37,5 мкм внутри меди D+ и D−. Дальше пара неизменна.
    for n,y in ((DP,135.25),(DM,134.75)):
        t, = [t for t in board.GetTracks() if t.GetNetname()==n and uid(t) not in previous]
        check(t.GetLayerName()=='F.Cu' and t.GetWidth()==140000 and t.IsLocked()
              and k.ToMM(t.GetStart())==(158.05,y) and k.ToMM(t.GetEnd())==(158.8,y),n)
    remaining = set(map(uid,board.GetTracks()))
    check(all(i not in remaining for z,i in contacts(before)-contacts(board)), 'Потерян контакт полигона')
    check(before.GetConnectivity().GetUnconnectedCount(False)==518 and
          board.GetConnectivity().GetUnconnectedCount(False)==497,'Баланс связности ULPI')
    print('PASS — 630 позиций, 7 перемещений, контуры исходных зон и вся медь вне перечня U6 сохранены.')
    dfm(board, out, previous)
    return prior


def dfm(board, out, previous):
    holes = [t for t in board.GetTracks() if isinstance(t,k.PCB_VIA) and uid(t) not in previous]
    check(len(holes)==35 and all(t.GetDrillValue()==200000 and t.GetWidth(k.F_Cu)==404000
                                for t in holes),'Тип перехода U6')
    drill_review(board,out,previous)
    csv_path = out/'ulpi-drill-review.csv'
    csv_path.write_bytes((out/'drill-review.csv').read_bytes())
    with csv_path.open() as stream:
        check(not list(csv.DictReader(stream)), 'Новое расстояние отверстие–трасса менее 10 mil')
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
    table(out/'ulpi-plane-drills.csv','gap_mm zone via_net via_x via_y',sorted(planes))
    check(min(planes)[0]>=.254, f'Сверление до полигона менее 10 mil {min(planes)}')
    lands = [p.GetBoundingBox() for p in board.GetPads() if p.GetAttribute()==k.PAD_ATTRIB_SMD]
    minimum = float('inf')
    moved = [p.GetBoundingBox() for p in board.GetPads() if p.GetParentFootprint().GetReference() in MOVES]
    for t in board.GetTracks():
        if not isinstance(t,k.PCB_VIA):
            continue
        x,y = k.ToMM(t.GetPosition())
        for box in (moved if uid(t) in previous else lands):
            l,u = k.ToMM(box.GetOrigin())
            r,v = k.ToMM(box.GetEnd())
            minimum = min(minimum,math.hypot(max(l-x,x-r,0),max(u-y,y-v,0))-t.GetDrillValue()/2e6)
    check(minimum>=.13,'Сверление рядом с SMD')
    print(f'PASS — 35 новых переходов. Сверление–полигон от {min(planes)[0]} мм, до SMD от {minimum:.3f} мм.')


def verify_ulpi(board, out, amd):
    tracks, pads, ground = defaultdict(list), defaultdict(list), []
    for p in board.GetPads():
        pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
        if isinstance(t,k.PCB_VIA) and t.GetNetname()==G:
            ground.append(k.ToMM(t.GetPosition()))
    for r,value in {'R110':'8.06k 1%', 'R111':'10k 5%', 'R112':'1k 1%',
                    'C316':'2.2uF 10V X7R', 'U6':'USB3320C-EZK', 'Y2':'SiT8008BI-12-33E-12.000000',
                    **{f'C{i}':'100nF 10V X7R' for i in [317,318,319,320,334]}}.items():
        check(board.FindFootprintByReference(r).GetValue()==value,r)
    for part in amd:
        check({p for p,v in amd[part].items() if v=='VCCO_MIO1_501'}=={'A13','B16','D12','E15'},part)
    hit = defaultdict(set)
    for zone,ident in contacts(board):
        hit[zone].add(ident)
    rails = {G:('GND-L2','U6.8 U6.14 U6.33 R110.2 R112.1 Y2.2 C316.2 C317.2 C318.2 C319.2 C320.2 C334.2'),
             V18:('Zynq-AUX-L4','U6.28 U6.30 C318.1 C319.1'),
             IO:('Zynq-MIO-L3','U6.11 U6.32 C320.1 U1.A13 U1.B16 U1.D12 U1.E15'),
             VUSB:('USB-logic-L6','Y2.1 Y2.4 C334.1'),
             P2:('P2-PHY-L6','U6.21 R111.1 C317.1 U56.6')}
    local = {REF:'U6.26 Y2.3', BIAS:'U6.24 R110.1', LDO:'U6.20 U6.23 C316.1', SENSE:'U6.22 R111.2'}
    rows = []
    for n,(zone,group) in rails.items():
        pp = {name(p):p for p in pads[n]}
        for pin in group.split():
            check(pin in pp and connected(board,pp[pin]) & hit[zone],f'Нет контакта {pin} с {zone}')
            rows.append((n,pin,zone,''))
    for n,group in local.items():
        check(set(map(name,pads[n]))==set(group.split()),n)
        check(connected(board,pads[n][0])==set(map(uid,pads[n]+tracks[n])),n)
        vias = [t for t in tracks[n] if isinstance(t,k.PCB_VIA)]
        check(len(vias)==int(n==LDO) and all(t.IsLocked() for t in tracks[n]),n)
        seg = [t for t in tracks[n] if not isinstance(t,k.PCB_VIA)]
        check(n==LDO or all(t.GetLayerName()=='F.Cu' for t in seg),n)
        length = sum(t.GetLength() for t in seg)/1e6
        rows.append((n,group,'tracks',round(length,5)))
    table(out/'ulpi-local.csv','net contacts connection xy_mm',rows)
    rows,returns,first,surface,model = [],[],{},{BIAS,REF},[]
    for n,(i,ball,pin) in BUS.items():
        expected = {'U1.'+ball, f'U6.{pin}'}
        if n==RESET:
            expected.add('R112.2')
        pp = {name(p):p for p in pads[n]}
        a,b = (amd[part][ball] for part in ('010','020'))
        check(a==b==f'PS_MIO{i}_501' and pp.keys()==expected,n)
        check(connected(board,pads[n][0])==set(map(uid,pads[n]+tracks[n])),n)
        check(all(t.IsLocked() for t in tracks[n]),'Защита '+n)
        holes = {k.ToMM(t.GetPosition()) for t in tracks[n] if isinstance(t,k.PCB_VIA)}
        seg = [t for t in tracks[n] if not isinstance(t,k.PCB_VIA)]
        check(all(t.GetWidth()==130000 for t in seg),n)
        if not holes:
            surface.add(n)
        paths = {(t.GetLayerName(), k.ToMM(t.GetStart())):t for t in seg}
        check(len(paths)==len(seg),n)
        layer = 'F.Cu'
        point = k.ToMM(pp['U1.'+ball].GetPosition())
        end = k.ToMM(pp[f'U6.{pin}'].GetPosition())
        length = defaultdict(float)
        used = set()
        while math.dist(point,end)>.013 or layer!='F.Cu':
            if point in holes:
                first.setdefault(n,point)
                used.add(point)
                prev = layer
                layer, = [l for l,p in paths if p==point]
                distance = min(math.dist(point,q) for q in ground)
                returns.append((n,*point,prev,layer,round(distance,5)))
                check(distance<2, f'Удалённый GND {n} {point} {distance}')
            t = paths.pop((layer,point))
            length[layer] += t.GetLength()/1e6
            point = k.ToMM(t.GetEnd())
        check(holes==used and (n==RESET)==bool(paths), 'Ответвление '+n)
        stub = sum(t.GetLength() for t in paths.values())/1e6
        check(n!=RESET or stub<2,n)
        main = sum(length.values())
        if n!=RESET:
            model.append(dict(net=n,U1=ball,main_mm=main))
        layers = ['F.Cu','In2.Cu','In3.Cu','In5.Cu','In7.Cu','B.Cu']
        rows.append((n,i,ball,pin,a,b,len(holes),round(main,6),round(stub,6),
                     *[round(length[l],6) for l in layers]))
    check(CLK in surface and len(returns)==24, 'Переходы ULPI')
    table(out/'ulpi.csv','net MIO U1 U6 AMD010 AMD020 vias main_mm branch_mm L1 L3 L4 L6 L8 L10',rows)
    table(out/'ulpi-returns.csv','net x_mm y_mm start end nearest_GND_mm',returns)
    print('PASS — 12 линий USB0 без ответвлений, RESETB, RBIAS, Y2, VBUS, LDO и питание. Все MIO обеих CLG400.')
    timing(board,out,model)
    return surface,first


def timing(board,out,model):
    # Та же квазистатическая модель поперечного сечения, что и у FIFO 0,13 мм.
    # Значения взяты из расчёта на сетке 2,5 мкм для PCBWay Regular 2.
    with (DATA.parent/'fifo-timing/fifo-impedance.csv').open() as f:
        dt = {r['profile']:float(r['ps_mm']) for r in csv.DictReader(f) if r['mesh_um']=='2.5'}
    result = routes_by_layer(board, model, depths(*STACKS[2]),dt)
    clk = result[CLK][1]
    xy = {r['net']:r['main_mm'] for r in model}
    times = [d for n,(_,d) in result.items() if n!=CLK]
    skew = max(times)-min(times)
    check(all(xy[n]>xy[CLK] for n in xy if n!=CLK) and min(times)>clk,'Опережение CLK')
    check(skew<100 and max(times)<2000,'Оценка меди по UG933')
    rows = []
    for n,(z,d) in result.items():
        # DS187, табл. 35 и DS00001792F, табл. 4-4. Идеальный такт, время в нс.
        rx = (d-clk)/1000
        tx = (d+clk)/1000
        period = 1000/60
        margins = [period-3-3.5-rx,rx] if n not in (CLK,'USB_ULPI_STP') else ['','']
        margins += [period-8.86-5-tx,1.7+tx] if n=='USB_ULPI_STP' or 'D[' in n else ['','']
        rows.append((n,round(xy[n],6),round(z,5),round(d,3),round(d-clk,3),
                     *(round(m,6) if m!='' else '' for m in margins)))
    table(out/'ulpi-delay.csv','net xy_mm z_mm flight_ps delta_CLK_ps to_PS_setup_ns to_PS_hold_ns '
          'to_PHY_setup_ns to_PHY_hold_ns',rows)
    print(f'ОЦЕНКА — CLK {clk:.3f} пс, DATA и управление {min(times):.3f}…{max(times):.3f} пс, '
          f'разброс {skew:.3f} пс. Без корпусов, джиттера и SI.')
