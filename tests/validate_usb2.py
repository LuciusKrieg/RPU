"""Проверка USB 2.0 на плате для validate_fanout.py. Длины считаются по оси меди."""
import copy
import csv
import gzip
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_aon_reset import USB, name, uid, drill_review
from validate_flyby import connected
from validate_port_control import plane_drills
from validate_root import HW, PROJECT, get, load

PAIRS = {
    'USB_UP': (('J3.A6','J3.B6','U7.3'), ('J3.A7','J3.B7','U7.1')),
    'HUB_UP': (('U7.4','U5.45'), ('U7.6','U5.46')),
    'P1': (('U5.1','U8.23'), ('U5.2','U8.25')),
    'USB_ZYNQ': (('U5.8','U6.18'), ('U5.9','U6.19')),
    'USB_FTDI': (('U5.17','U4.8'), ('U5.18','U4.7')),
}
SIGNALS = {USB+base+'_D'+pol for base in PAIRS for pol in 'PM'}
DATA = PROJECT/'docs/validation/usb2'


def unchanged(now, board, out):
    """Сверка с предыдущей платой. Допускаются только перечисленные замены."""
    with tempfile.TemporaryDirectory() as work:
        source = Path(work)/'before.kicad_pcb'
        source.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old = load(source)
    before = gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(before), 'Правила до USB2')
    for key in ('net','general','setup','layers','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(old,key)==get(now,key),key)

    def objects(root,kind):
        items = get(root,kind)
        by_id = {get(t,'uuid')[0][1]:t for t in items}
        check(len(by_id)==len(items), 'Повтор UUID '+kind)
        return by_id

    prior, current = objects(old,'footprint'), objects(now,'footprint')
    check(len(prior)==630 and prior.keys()==current.keys(), 'Состав платы USB2')
    for key, fp in prior.items():
        ref = get(fp,'property')[0][2]
        if ref not in ('C317','C405'):
            check(fp==current[key],ref)
            continue
        target = copy.deepcopy(fp)
        get(target,'at')[0][1:] = ['160.55','133.7','90'] if ref=='C317' else ['154.32','99.32','-90']
        if ref=='C317':
            for kind in ('pad','property','fp_text'):
                for element in get(target,kind):
                    at = get(element,'at')[0]
                    at[3] = str((int(at[3])+180)%360)
        check(sorted(target,key=str)==sorted(current[key],key=str),ref)

    def outline(z):
        return [v for v in z if not (isinstance(v,list) and v[0]=='filled_polygon')]

    zones = objects(now,'zone')
    for key,z in objects(old,'zone').items():
        check(outline(z)==outline(zones.pop(key)), 'Исходный контур '+key)
    check({get(z,'name')[0][1] for z in zones.values()} ==
          {'USB2-'+s for s in 'UP ESD TYPEC U5 U5E U8 P1 P3 U4 U6'.split()} and
          all(get(z,'keepout') for z in zones.values()) and len(zones)==10,'Области USB2')
    nets = {n[1]:n[2] for n in get(now,'net')}
    removed = {
        'via': {(158.95,135.48),(153.23,96.85),(153.27,98.3),(165.73,96.2),
                (164.77,96.2),(175.185,98.9),(158.95,134.52),(166.28,95.95)},
        'segment': {(152.98,97.1),(159.5,134.52),(158.73,133.75),(152.98,97.5),
                    (165.73,96.75),(152.82,98.3),(159.5,135.48),(174.385,99.7),
                    (152.02,97.5),(164.77,96.75),(166.78,95.95),(167.48,95.25)},
    }
    allowed = {'GND','+5V_P2','+3V3_P1','+1V2_USB_HUB','+3V3_USB'}
    original_ids = set()
    for kind, count in [('via',1298),('segment',3745)]:
        previous, current = objects(old,kind), objects(now,kind)
        check(len(previous)==count, kind)
        original_ids.update(previous)
        for key,item in previous.items():
            if key in current:
                check(item==current.pop(key), 'Изменена исходная медь '+key)
                continue
            pt = tuple(map(float,get(item,'at' if kind=='via' else 'start')[0][1:3]))
            check(nets[get(item,'net')[0][1]] in allowed and pt in removed[kind], 'Удалена медь '+key)
            removed[kind].remove(pt)
        check(not removed[kind],kind)
        added = Counter(nets[get(t,'net')[0][1]] for t in current.values())
        check(set(added) <= allowed|SIGNALS, 'Новые цепи '+kind)
        if kind=='via':
            check(added==Counter({n:2 for n in SIGNALS})+Counter({'GND':11,'+3V3_USB':1,'+5V_P2':1}), 'Состав переходов USB2')
        else:
            counts = {'GND':4, '+5V_P2':3, '+3V3_P1':1, '+1V2_USB_HUB':2, '+3V3_USB':4}
            check({n:added[n] for n in allowed}==counts, 'Изменения питания USB2')
    # Консервативная проверка от сверления до прямоугольника SMD, включая свою цепь.
    lands = [(p.GetParentFootprint().GetReference(),p.GetBoundingBox()) for p in board.GetPads()
             if p.GetAttribute()==k.PAD_ATTRIB_SMD]
    minimum = float('inf')
    for via in board.GetTracks():
        if not isinstance(via,k.PCB_VIA):
            continue
        new = uid(via) not in original_ids
        x,y=k.ToMM(via.GetPosition())
        for ref,box in lands:
            if not new and ref not in ('C317','C405'):
                continue
            left,top=k.ToMM(box.GetOrigin())
            right,bottom=k.ToMM(box.GetEnd())
            gap=math.hypot(max(0,left-x,x-right),max(0,top-y,y-bottom))-via.GetDrillValue()/2e6
            minimum=min(minimum,gap)
    check(minimum>0, 'Сверление пересекает площадку SMD')
    print(f'PASS — от новых сверлений до SMD и от сверлений до перемещённых SMD минимум {minimum:.3f} мм.')
    drill_review(board,out,original_ids)
    plane_drills(board,out,original_ids)
    for filename in ['plane-drills.csv','drill-review.csv']:
        (out/('usb2-'+filename)).write_bytes((out/filename).read_bytes())
    with (out/'drill-review.csv').open() as f:
        check(not list(csv.DictReader(f)), 'Нарушение 10 mil USB2')
    print('PASS — 628 позиций без изменений, перенесены C317 и C405. Заменены 12 отрезков и 8 переходов питания.')
    return old


def ground_check(board, out, tracks, pads):
    """Проверка кромок по заполненным полигонам. Пропускаем только собственные выходы."""
    zones={z.GetZoneName():z for z in board.Zones()}
    rows=[]
    cover=zones['Zynq-PL-L7']
    check(cover.GetFirstLayer()==k.In6_Cu and cover.GetNetname()=='+1V0_PL', 'Опора P3 на L7')
    for n,items in sorted(tracks.items()):
        antipads = [(k.ToMM(t.GetPosition()),.50) for t in items if isinstance(t,k.PCB_VIA)]
        antipads.extend((k.ToMM(p.GetPosition()),p.GetSize().x/2e6+.235) for p in pads[n].values()
                        if p.GetAttribute()==k.PAD_ATTRIB_PTH)
        counts=Counter()
        for t in items:
            if isinstance(t,k.PCB_VIA):
                continue
            a,c=k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
            length=math.dist(a,c)
            normal=((c[1]-a[1])/length,(a[0]-c[0])/length)
            layer=2 if t.GetLayer()==k.F_Cu else 9
            zone=zones[f'GND-L{layer}']
            points=math.ceil(length/.02)
            for i in range(points+1):
                xy=tuple(l+(r-l)*i/points for l,r in zip(a,c))
                if any(math.dist(q,xy)<radius for q,radius in antipads):
                    continue
                if t.GetLayer()==k.In7_Cu and abs(xy[0]-151)>.02:
                    center=k.VECTOR2I(*(round(x*1e6) for x in xy))
                    covered=cover.HitTestFilledArea(k.In6_Cu,center)
                    check(covered==(t.GetWidth()==115000), f'L7 над P3 у {xy}')
                for direction in [-.5,0,.5]:
                    point=k.VECTOR2I(*(round(o*1e6+direction*t.GetWidth()*w) for o,w in zip(xy,normal)))
                    check(zone.HitTestFilledArea(zone.GetFirstLayer(),point), f'Нет земли L{layer} под {n} у {xy}')
                    counts[layer]+=1
        check(set(counts)=={2,9}, n)
        rows.append((n,counts[2],counts[9]))
    with (out/'usb2-ground.csv').open('w',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['net','samples_L2','samples_L9'])
        writer.writerows(rows)
    print(f'PASS — USB2, под осью и обеими кромками GND на L2/L9, {sum(x+y for _,x,y in rows)} точек.')


def paths(board, out, ground):
    pads, tracks = defaultdict(dict),defaultdict(list)
    for p in board.GetPads():
        if p.GetNetname() in SIGNALS:
            pads[p.GetNetname()][name(p)] = p
    for t in board.GetTracks():
        if t.GetNetname() in SIGNALS:
            tracks[t.GetNetname()].append(t)
    check(set(tracks)==set(pads)==SIGNALS, 'USB2, состав')
    ground_check(board,out,tracks,pads)
    results,ret = defaultdict(list),[]
    for base,spec in PAIRS.items():
        for pol,contacts in zip('PM',spec):
            net = USB+base+'_D'+pol
            pp,parts = pads[net],tracks[net]
            check(set(pp)==set(contacts),net)
            check(connected(board,pp[contacts[0]])==set(map(uid,parts+list(pp.values()))),'Разрыв '+net)
            inner = base=='USB_FTDI'
            second = 'In7.Cu' if inner else 'B.Cu'
            edges = defaultdict(dict)
            vias = []
            for t in parts:
                check(t.IsLocked(), 'Незафиксированная трасса '+net)
                pos = k.ToMM(t.GetPosition())
                if isinstance(t,k.PCB_VIA):
                    vias.append(pos)
                    dist=min(math.dist(pos,g) for g in ground)
                    check(dist<1.6 and t.GetWidth(k.F_Cu)==404000 and t.GetDrillValue()==200000,
                          f'Переход {net} {pos} GND {dist}')
                    ret.append((net,*pos,round(dist,5)))
                    continue
                layer=t.GetLayerName()
                a,b=k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
                width=140000
                if layer=='In7.Cu':
                    # Край полигона +1V0_PL на L7 проходит при X=151 мм.
                    check(not min(a[0],b[0])<151<max(a[0],b[0]), 'Смена профиля P3')
                    if max(a[0],b[0])<=151:
                        width=115000
                check(layer in ('F.Cu',second) and t.GetWidth()==width,net)
                check(b not in edges[a], 'Дубль '+net)
                edges[a][b]=edges[b][a]=(layer,math.dist(a,b))
            check(len(vias)==2 and all({s for s,_ in edges[v].values()}=={'F.Cu',second} for v in vias),net)
            check(sum(map(len,edges.values()))==2*(len(edges)-1), 'Петля '+net)
            origin = k.ToMM(pp[contacts[-1]].GetPosition())
            todo=[(origin,None,0,0)]
            lengths={}
            while todo:
                a,parent,front,back=todo.pop()
                check(a not in lengths,net)
                lengths[a]=(front,back)
                for b,(layer,size) in edges[a].items():
                    if b!=parent:
                        todo.append((b,a,front+size*(layer=='F.Cu'),back+size*(layer==second)))
            points={k.ToMM(p.GetPosition()) for p in pp.values()}
            check(len(lengths)==len(edges) and points<=lengths.keys() and
                  {p for p,adj in edges.items() if len(adj)==1}<=points, 'Ответвления '+net)
            for ref in contacts[:-1]:
                key = base+'_'+ref[3] if base=='USB_UP' else base
                f,s=lengths[k.ToMM(pp[ref].GetPosition())]
                results[key].append((ref,contacts[-1],f,s,second))
    with (out/'return-vias.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['net','x_mm','y_mm','nearest_gnd_via_mm'])
        w.writerows(sorted(ret))
    with (out/'usb2.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('pair dp_from dp_to dm_from dm_to second_layer dp_front_mm dp_second_mm dm_front_mm dm_second_mm dp_mm dm_mm skew_mm'.split())
        for key,(p,m) in results.items():
            dp,dm=sum(p[2:4]),sum(m[2:4])
            diff=abs(dp-dm)
            check(diff<.20, f'{key} разбег {diff}')
            w.writerow([key,*p[:2],*m[:2],p[4],*[round(v,6) for v in (*p[2:4],*m[2:4],dp,dm,diff)]])
            print(f'PASS — {key}, длины в плоскости D+ {dp:.4f}, D− {dm:.4f}, разбег {diff:.4f} мм.')
        for side in ('A','B'):
            total=[sum(n[i][2]+n[i][3] for n in [results['USB_UP_'+side],results['HUB_UP']]) for i in [0,1]]
            check(abs(total[0]-total[1])<.20,'J3 '+side)
            print(f'PASS — J3.{side} → U7 → U5, медь {total[0]:.4f} / {total[1]:.4f} мм.')
    print(f'PASS — 22 контакта USB2, 20 переходов, ближайший GND не далее {max(v[-1] for v in ret):.3f} мм.')
    return SIGNALS
