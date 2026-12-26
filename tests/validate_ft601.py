"""FT601Q-B, таблица 3.1 FT_001118 v1.06. Запускается из validate_fanout.py."""
import csv
import gzip
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_root import HW, PROJECT, get, load
from validate_flyby import connected, plane_anchors
from validate_aon_reset import drill_review, name, uid
from validate_port_control import plane_drills

DATA = PROJECT / 'docs/validation/ft601'
CORE, REF, XI, XO = ('/10_USB/10A_FIFO/FT_' + suffix for suffix in ('CORE', 'RREF', 'XI', 'XO'))
IO, P1 = '+1V8_PL_IO', '+3V3_P1'
MOVED = {
    'C404': (154.59,100.19,-90), 'C405': (154.95,98.15,90),
    'C411': (147,89.66,180), 'C412': (142.26,91.82,90), 'C413': (142.26,96.38,-90),
    'C414': (146.02,101.3,0), 'C415': (143.23,101.26,180), 'C418': (148.98,89.66,0),
    'C419': (151.6,88.58,90), 'R203': (154.22,96.13,0), 'Y4': (157.69,99.19,90)
}


def preserve(now, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'before.kicad_pcb'
        path.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old = load(path)
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(
        gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())), 'Потеряны правила до FT601')
    for key in ('net','general','setup','layers','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(now,key)==get(old,key),key)

    def objects(root,kind):
        entries = get(root,kind)
        items = {get(t,'uuid')[0][1]:t for t in entries}
        check(len(items)==len(entries), 'UUID '+kind)
        return items

    def fields(fp):
        return (fp[1],get(fp,'attr'),get(fp,'layer'),[v[1:3] for v in get(fp,'property')],
                [(p[1:4],*[get(p,k) for k in ('uuid','net','size','layers')]) for p in get(fp,'pad')])

    before, after = objects(old,'footprint'), objects(now,'footprint')
    check(len(before)==630 and before.keys()==after.keys(), 'Состав платы FT601')
    moved = set()
    for key,fp in before.items():
        ref = get(fp,'property')[0][2]
        if ref not in MOVED:
            check(fp==after[key],ref)
        else:
            f = board.FindFootprintByReference(ref)
            check((*k.ToMM(f.GetPosition()),f.GetOrientationDegrees())==MOVED[ref] and
                  fields(fp)==fields(after[key]),ref)
            moved.add(ref)
    check(moved==MOVED.keys(), 'Перемещения FT601')

    def outline(z):
        return [v for v in z if not (isinstance(v,list) and v[0]=='filled_polygon')]

    zones = objects(now,'zone')
    for key,z in objects(old,'zone').items():
        check(outline(z)==outline(zones.pop(key)), 'Исходный контур '+key)
    check(len(zones)==3 and {get(z,'name')[0][1] for z in zones.values()}==
          {'FT-IO-L6','FT-core-L4','FT601-local'},'Новые области FT601')
    removed = {'via': {(153.53,99.),(153.53,96.15)},
               'segment': {(152.98,99.),(152.98,96.),(153.38,96.)}}
    added = {'via': {'GND':14,CORE:8,IO:5},
             'segment': {'GND':39,CORE:33,IO:24,REF:3,XI:7,XO:6}}
    nets = {n[1]:n[2] for n in get(now,'net')}
    prior = set()
    for kind,count in [('via',1351),('segment',4097)]:
        previous,current = objects(old,kind),objects(now,kind)
        prior.update(previous)
        check(len(previous)==count, 'Исходные объекты '+kind)
        for key,t in previous.items():
            if key in current:
                check(t==current.pop(key), 'Изменена медь '+key)
                continue
            pt = tuple(map(float,get(t,'start' if kind=='segment' else 'at')[0][1:3]))
            check(nets[get(t,'net')[0][1]]=='GND' and pt in removed[kind], 'Удалена медь '+key)
            removed[kind].remove(pt)
        check(not removed[kind] and Counter(nets[get(t,'net')[0][1]] for t in current.values())
              ==added[kind], kind)
    drill_review(board,out,prior)
    plane_drills(board,out,prior)
    for filename in ['plane-drills.csv','drill-review.csv']:
        (out/('ft-'+filename)).write_bytes((out/filename).read_bytes())
    with (out/'ft-drill-review.csv').open() as f:
        check(not list(csv.DictReader(f)), 'Нарушение 10 mil FT601')
    lands = [p.GetBoundingBox() for p in board.GetPads() if p.GetAttribute()==k.PAD_ATTRIB_SMD]
    minimum = float('inf')
    for t in board.GetTracks():
        if not isinstance(t,k.PCB_VIA) or uid(t) in prior:
            continue
        x,y = k.ToMM(t.GetPosition())
        check(t.GetDrillValue()==200000 and t.GetWidth(k.F_Cu)==404000, 'Размер перехода')
        for box in lands:
            l,u = k.ToMM(box.GetOrigin())
            r,v = k.ToMM(box.GetEnd())
            minimum = min(minimum,math.hypot(max(l-x,x-r,0),max(u-y,y-v,0))-.1)
    check(minimum>=.13,'Сверление рядом с SMD')
    print(f'PASS — FT601, 619 позиций и прежние сигнальные трассы сохранены. От новых сверлений до SMD минимум {minimum:.3f} мм.')
    return old


def verify_ft(board, out, zones):
    # Номера FT601Q, включая местный номер EP. FT600Q имеет другую нумерацию.
    functions = {'AVDD':[2], 'VD10':[3,30,33,48], 'DV10':[39], 'VCCIO':[14,49,59,68],
                 'VCC33':[20,24,38], 'VDDA':[28], 'XI':[21], 'XO':[22], 'RREF':[27]}
    u = board.FindFootprintByReference('U8')
    check(u.GetValue()=='FT601Q-B' and u.GetFPIDAsString()=='RPU_USB:QFN-76-1EP_9x9mm_P0.4mm_EP5.81x6.31mm','U8')
    for fn,pins in functions.items():
        check(sorted(int(p.GetNumber()) for p in u.Pads() if p.GetPinFunction()==fn)==pins,fn)
    y4 = board.FindFootprintByReference('Y4')
    check(y4.GetValue()=='30 MHz' and y4.GetFPIDAsString()=='RPU_Clock:Abracon_ABM3_5032_2P','Y4')
    for i,dy in [('1',2050000),('2',-2050000)]:
        p = y4.FindPadByNumber(i)
        box = p.GetBoundingBox()
        d = p.GetPosition()-y4.GetPosition()
        check((d.x,d.y,box.GetWidth(),box.GetHeight())==(0,dy,2400000,1900000),'ABM3 '+i)
    for ref,value in [('R203','1.6k 1%'),('C419','4.7uF')]+[(f'C{i}','100nF') for i in range(406,419)]:
        fp = board.FindFootprintByReference(ref)
        check(fp.GetValue()==value and not fp.IsDNP(),ref)
    expect = {
        CORE: 'U8.2 U8.3 U8.30 U8.33 U8.39 U8.48 C414.1 C415.1 C416.1 C417.1 C418.1 C419.1',
        IO: 'U8.14 U8.49 U8.59 U8.68 C410.1 C411.1 C412.1 C413.1 R202.1 R207.1 R208.1 R209.1',
        P1: 'U8.20 U8.24 U8.28 U8.38 C406.1 C407.1 C408.1 C409.1',
        'GND': 'U8.1 U8.26 U8.29 U8.36 U8.77 R203.2 '+' '.join(f'C{i}.2' for i in range(404,420)),
        XI: 'U8.21 C404.1 Y4.1', XO: 'U8.22 C405.1 Y4.2', REF: 'U8.27 R203.1'
    }
    tracks = defaultdict(list)
    pads = defaultdict(dict)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()][name(p)] = p
    for zn,layer,n in [('FT-core-L4',k.In3_Cu,CORE),('FT-IO-L6',k.In5_Cu,IO)]:
        z = zones[zn]
        check(z.GetNetname()==n and z.IsOnLayer(layer) and z.GetFilledPolysList(layer).OutlineCount()==1,zn)
        shape = z.GetFilledPolysList(layer)
        for t in board.GetTracks():
            if isinstance(t,k.PCB_VIA) and t.GetNetname()!=n:
                check(shape.SquaredDistance(t.GetPosition())**.5-t.GetDrillValue()/2>=254000,zn+' 10 mil')
    sources = {IO:'Zynq-IO-L8',CORE:'FT-core-L4',P1:'P1-USB-L3','GND':'GND-L2'}
    rows = []
    lines = []
    for n,contacts in expect.items():
        names = contacts.split()
        check(set(names)<=pads[n].keys(),n)
        if n in (XI,XO,REF,CORE):
            check(set(names)==pads[n].keys(),n)
        for key in names:
            p = pads[n][key]
            rows.append((key,n,*k.ToMM(p.GetPosition()),sources.get(n,'F.Cu')))
        if n in sources:
            anchors = plane_anchors(board,zones[sources[n]],tracks[n])
            for t in [pads[n][key] for key in names]+(tracks[n] if n==CORE else []):
                check(connected(board,t) & anchors, f'Обрыв {n} у {k.ToMM(t.GetPosition())}')
            continue
        pp = [pads[n][key] for key in names]
        check(connected(board,pp[0])==set(map(uid,pp+tracks[n])),n)
        degree = Counter()
        length = 0.
        samples = 0
        for t in tracks[n]:
            check(not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.F_Cu and t.IsLocked(),n)
            a,b = k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
            degree.update([a,b])
            size = math.dist(a,b)
            length += size
            count = math.ceil(size/.02)
            for i in range(count+1):
                for side in (-.5,0,.5):
                    x,y = [round((u+(v-u)*i/count)*1e6+side*t.GetWidth()*norm/size)
                           for u,v,norm in zip(a,b,[a[1]-b[1],b[0]-a[0]])]
                    check(zones['GND-L2'].HitTestFilledArea(k.In1_Cu,k.VECTOR2I(x,y)),f'Опора {n} {x} {y}')
                    samples += 1
        check(max(degree.values())==2 and {p for p,d in degree.items() if d==1}==
              {k.ToMM(p.GetPosition()) for p in (pp[0],pp[-1])} and
              all(degree[k.ToMM(p.GetPosition())]==2 for p in pp[1:-1]),n)
        check(length < (1.5 if n==REF else 6.5), 'Изменена длина '+n)
        lines.append((n,names[0],names[-1],round(length,5),samples))
        print(f'PASS — {n}, F.Cu, {length:.4f} мм, без переходов. Опора GND в {samples} точках.')
    for file,header,values in [('ft-pads','contact net x_mm y_mm reference',rows),
                               ('ft-traces','net start end mm gnd_samples',lines)]:
        with (out/(file+'.csv')).open('w',newline='') as f:
            report = csv.writer(f,lineterminator='\n')
            report.writerow(header.split())
            report.writerows(values)
    print(f'PASS — FT601Q. Проверены {len(rows)} площадки, отдельная FT_CORE, VCCIO, питание PHY, GND и ABM3.')
    return set(expect), {XI,XO,REF}
