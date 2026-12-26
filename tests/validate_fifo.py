"""Приёмка меди U8–U1 по плате, таблице FTDI и двум картам CLG400."""
import csv
import gzip
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_root import HW, PROJECT, get, load
from validate_aon_reset import drill_review, name, uid
from validate_flyby import connected
from validate_zynq_pl import fifo
from validate_ft601 import CORE, IO

DATA = PROJECT / 'docs/validation/fifo'
PL = '+1V0_PL'
BUS = {n for ball,n,direction,pin in fifo()}
MOVES = {'C109':(126.6,117,180),'C143':(135.7,102.79,180),
         'C413':(142.2,96.38,-90),'C414':(146.02,101.41,0),'C418':(148.98,88.38,0),
         'R207':(147.25,100,90),'R208':(148.50,100,90)}
REMOVED = {
    'segment': {(133.975,114),(134.4,114.425),(134.8,114.7),(135.525,114),(135.7,115.925),
                (135.7,117.475),(135.825,114.3),(136,117.775),(136.525,115.1),(137.2,119.5),
                (142.26,95.9),(142.26,96.86),(143.5625,95.9),(146.5,101.3),(147.52,101.06),
                (147.52,101.25),(148,90.48),(148.5,89.66),(148.5,89.98),(149.1,98.94),(149.46,89.66)},
    'via': {(134.4,115.1),(136,118.275),(136.8,119.1),(141.59,96.86),(146.5,100.68),
            (147.88,100.7),(149.46,89.02)}}
ADDED = {'segment': {'GND':8, IO:8, CORE:3, PL:1, 'FIFO':1297},
         'via': {'GND':13, IO:2, PL:1, 'FIFO':120}}


def table(path, header, rows):
    with path.open('w', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(header.split())
        writer.writerows(rows)


def review(board, previous, out):
    holes = [t for t in board.GetTracks() if isinstance(t,k.PCB_VIA) and uid(t) not in previous]
    check(len(holes)==136 and all(t.GetDrillValue()==200000 and t.GetWidth(k.F_Cu)==404000
                                  for t in holes),'Тип перехода FIFO')
    drill_review(board,out,previous)
    (out/'fifo-drill-review.csv').write_bytes((out/'drill-review.csv').read_bytes())
    with (out/'fifo-drill-review.csv').open() as stream:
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
    table(out/'fifo-plane-drills.csv','gap_mm zone via_net via_x via_y',sorted(planes))
    check(len(gaps)<=243 and sum(p[0]<.254 for p in planes)<=382,'Новые отступления от 10 mil')
    check(min(gaps+[p[0] for p in planes]) >= .2032, 'Сверление до внутренней меди менее 8 mil')
    lands = [p.GetBoundingBox() for p in board.GetPads() if p.GetAttribute()==k.PAD_ATTRIB_SMD]
    minimum = float('inf')
    for t in holes:
        x,y = k.ToMM(t.GetPosition())
        for box in lands:
            l,u = k.ToMM(box.GetOrigin())
            r,v = k.ToMM(box.GetEnd())
            minimum = min(minimum,math.hypot(max(l-x,x-r,0),max(u-y,y-v,0))-.1)
    check(minimum>=.13,'Сверление рядом с SMD')
    print(f'OPEN — PCBWay. Новые пары сверление–полигон менее 10 mil — {sum(p[0]<.254 for p in planes)}, '
          f'минимум {min(planes)[0]} мм. Сверление–SMD не менее {minimum:.3f} мм.')


def preserve_fifo(now, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old, prior_board = load(path), k.LoadBoard(str(path))
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(
        gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())), 'Потеряны правила до FIFO')
    for key in ('net','general','setup','layers','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(now,key)==get(old,key),key)

    def objects(root,kind):
        entries = get(root,kind)
        items = {get(t,'uuid')[0][1]:t for t in entries}
        check(len(items)==len(entries), 'UUID '+kind)
        return items

    def fields(fp):
        return (fp[1],get(fp,'attr'),[v[1:3] for v in get(fp,'property')],
                [(p[1:4],*[get(p,k) for k in ('uuid','net','size')]) for p in get(fp,'pad')])

    before, after = objects(old,'footprint'), objects(now,'footprint')
    check(len(before)==630 and before.keys()==after.keys(), 'Состав платы FIFO')
    moved = set()
    for key,fp in before.items():
        ref = get(fp,'property')[0][2]
        if ref not in MOVES:
            check(fp==after[key],ref)
        else:
            f = board.FindFootprintByReference(ref)
            check((*k.ToMM(f.GetPosition()),f.GetOrientationDegrees())==MOVES[ref] and
                  f.IsFlipped()==(ref in ('C143','R207','R208')) and fields(fp)==fields(after[key]),ref)
            moved.add(ref)
    check(moved==MOVES.keys(), 'Перемещения FIFO')
    zones = objects(now,'zone')
    for key,z in objects(old,'zone').items():
        zn = get(z,'name')[0][1]
        ignore = {'filled_polygon'}
        if zn in ('Zynq-IO-L8','Zynq-PS-L6','Zynq-AUX-L4'):
            ignore.add('polygon')
        def outline(zone):
            return [v for v in zone if not (isinstance(v,list) and v[0] in ignore)]
        check(outline(z)==outline(zones.pop(key)),zn)
    check(not zones, 'Изменён состав зон')
    nets = {n[1]:n[2] for n in get(now,'net')}
    prior = set()
    for kind,count in [('via',1376),('segment',4206)]:
        previous,current = objects(old,kind),objects(now,kind)
        prior.update(previous)
        check(len(previous)==count, 'Исходные объекты '+kind)
        removed = REMOVED[kind].copy()
        for key,t in previous.items():
            if key in current:
                check(t==current.pop(key), 'Изменена медь '+key)
                continue
            pt = tuple(map(float,get(t,'start' if kind=='segment' else 'at')[0][1:3]))
            check(nets[get(t,'net')[0][1]] in ('GND',IO,PL,CORE) and pt in removed,'Удалена медь '+key)
            removed.remove(pt)
        added = [nets[get(t,'net')[0][1]] for t in current.values()]
        check(not removed and Counter('FIFO' if n in BUS else n for n in added)==ADDED[kind], kind)
    def anchors(b):
        vv = defaultdict(list)
        for t in b.GetTracks():
            if isinstance(t,k.PCB_VIA):
                vv[t.GetNetname()].append(t)
        return {(z.GetZoneName(),uid(t)) for z in b.Zones() if not z.GetIsRuleArea()
                for t in vv[z.GetNetname()] if z.HitTestFilledArea(z.GetFirstLayer(),t.GetPosition())}
    remaining = set(map(uid,board.GetTracks()))
    check(all(i not in remaining for z,i in anchors(prior_board)-anchors(board)), 'Потерян контакт полигона')
    review(board,prior,out)
    print('PASS — все исходные сигнальные дорожки и контакты оставшихся переходов с полигонами сохранены.')
    return old,prior_board


def verify_fifo(board,out,amd):
    pads, tracks, gnd = defaultdict(list),defaultdict(list),[]
    for p in board.GetPads():
        pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
        if isinstance(t,k.PCB_VIA) and t.GetNetname()=='GND':
            gnd.append(k.ToMM(t.GetPosition()))
    rows,via_rows,surface,first = [],[],set(),{}
    pulls = {'FIFO_WR_N':'R207.2','FIFO_RD_N':'R208.2','FIFO_OE_N':'R209.2'}
    for ball,n,direction,pin in fifo():
        a,b = (amd[z][ball] for z in ('010','020'))
        check(a==b and a.endswith(('_34','_35')) and (n!='FIFO_CLK' or a=='IO_L12P_T1_MRCC_34'),n)
        expected = {'U1.'+ball,'U8.'+str(pin)}
        if n in pulls:
            expected.add(pulls[n])
        pp = {name(p):p for p in pads[n]}
        check(expected==pp.keys() and connected(board,pads[n][0])==set(map(uid,pads[n]+tracks[n])),n)
        check(all(t.IsLocked() for t in tracks[n]), 'Защита '+n)
        holes = {k.ToMM(t.GetPosition()) for t in tracks[n] if isinstance(t,k.PCB_VIA)}
        seg = [t for t in tracks[n] if not isinstance(t,k.PCB_VIA)]
        check(all(t.GetWidth()==130000 for t in seg), 'Ширина '+n)
        if not holes:
            surface.add(n)
        for pt in sorted(holes):
            via_rows.append((n,*pt,round(min(math.dist(pt,q) for q in gnd),5)))
        point = k.ToMM(pp['U1.'+ball].GetPosition())
        length = defaultdict(float)
        # Основной путь направлен U1 → U8. Отвод идёт от резистора к основной трассе.
        paths = {(t.GetLayerName(), k.ToMM(t.GetStart())):t for t in seg}
        check(len(paths)==len(seg),n)
        layer = 'F.Cu'
        dest = pp['U8.'+str(pin)]
        while math.dist(point,k.ToMM(dest.GetPosition()))>.013 or layer!='F.Cu':
            if point in holes:
                first.setdefault(n,point)
                layer, = [l for l,p in paths if p==point]
            t = paths.pop((layer,point))
            length[layer] += t.GetLength()/1e6
            point = k.ToMM(t.GetEnd())
        stub = sum(t.GetLength()/1e6 for t in paths.values())
        check((n in pulls)==bool(stub), 'Ответвление '+n)
        layers = ['F.Cu','In2.Cu','In3.Cu','In5.Cu','In7.Cu','B.Cu']
        rows.append((n,ball,pin,direction,a,b,len(holes),round(sum(length.values()),6),
                     round(stub,6),*[round(length[l],6) for l in layers]))
    check(len(rows)==42 and sum(len(pads[n]) for n in BUS)==87,'Состав FIFO')
    table(out/'fifo.csv','net U1 U8 PL_direction AMD010 AMD020 vias main_mm stub_mm L1 L3 L4 L6 L8 L10',rows)
    table(out/'fifo-returns.csv','net x_mm y_mm nearest_GND_mm',via_rows)
    clk = next(r[7] for r in rows if r[0]=='FIFO_CLK')
    short = [r[0] for r in rows if r[0].startswith(('FIFO_DATA','FIFO_BE')) and r[7]<=clk]
    print(f'PASS — 42 цепи U1–U8, 87 контактов, 3 отвода, {len(via_rows)} переходов, обе CLG400.')
    check(not short, 'DATA или BE короче CLK')
    print(f'PASS — длины по AN_430 §2.7. CLK {clk} мм. DATA/BE короче или равны CLK — {len(short)} из 36.')
    return surface,first
