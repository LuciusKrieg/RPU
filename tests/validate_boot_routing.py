"""Проверка загрузочной памяти на заполненной плате. Вход через validate_fanout."""
import csv
import gzip
import math
import tempfile
from collections import defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_root import HW, PROJECT, get, load
from validate_fifo import name, uid, table, connected
from validate_fifo_timing import contacts
from validate_ft2232 import DEBUG, dfm, preserve as preserve_debug
from validate_flyby import plane_anchors
from fifo_model import STACKS, depths, LAYERS

DATA = PROJECT / 'docs/validation/boot-routing'
CARD = '/12_Boot_Storage/SD_CLK_CARD'
MIO = {1:'QSPI_CS_B', 6:'QSPI_SCK', 7:'BOOT_VMODE0', 8:'BOOT_VMODE1',
       40:'SD0_CLK', 41:'SD0_CMD', **{i+2:f'QSPI_DQ[{i}]' for i in range(4)},
       **{i+42:f'SD0_D[{i}]' for i in range(4)}}
NETS = set(MIO.values()) | {CARD, 'BOOT5_BIAS'}
CHANGES = {'+3V3_CONFIG', '+3V3_MIO', '+1V8_AUX', '+1V8_XADC', 'GND', 'DDR_VRP',
           'DDR_VRN', 'RF_RX_DATA[8]', '/13_Power_Management/PG_IO', 'USB_ULPI_DIR',
           *[f'USB_ULPI_D[{j}]' for j in (0,1,3,5,6)]}
MOVES = set('C128 C203 C204 C833 JP1 R3 R7 R9 R11 R541 R543 U41'.split())


def preserve_boot(native, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'before.kicad_pcb'
        path.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old, before = load(path), k.LoadBoard(str(path))
        prior = preserve_debug(old, before, out)
    for key in ('general','setup','layers','net','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(old,key)==get(native,key),key)

    def objects(root,kind):
        records = get(root,kind)
        items = {get(r,'uuid')[0][1]:[x for x in r if not
                 (isinstance(x,list) and x[0]=='filled_polygon')] for r in records}
        check(len(items)==len(records),'Повтор UUID '+kind)
        return items

    zones = objects(native,'zone')
    for key,row in objects(old,'zone').items():
        check(zones.pop(key)==row,'Изменён полигон '+key)
    check({get(z,'name')[0][1] for z in zones.values()}==
          {'Boot-MIO-L6','Boot-AUX','Boot-IO'},'Зоны памяти')
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(
          gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())), 'Правила до памяти')
    texts = objects(native,'gr_text')
    for key, row in objects(old,'gr_text').items():
        new = texts.pop(key)
        if row[1]=='BOOT':
            check(get(new,'at')[0][1:3]==['135.6','137.9'], 'Положение BOOT')
            row[row.index(get(row,'at')[0])] = get(new,'at')[0]
        check(row==new,'Надпись '+key)
    check(not texts,'Новые надписи')
    fp = objects(native,'footprint')
    moved = set()
    for key,row in objects(old,'footprint').items():
        new = fp.pop(key)
        if row==new:
            continue
        ref = get(row,'property')[0][2]
        moved.add(ref)

        def identity(item):
            return (item[1],get(item,'path'),get(item,'attr'), [x[1:3] for x in get(item,'property')],
                    {get(p,'uuid')[0][1]:(p[1:4],get(p,'net'),get(p,'size')) for p in get(item,'pad')})
        check(identity(row)==identity(new), ref)
    check(not fp and moved==MOVES, f'Размещение {moved}')
    removed = set((DATA/'removed-uuids.txt').read_text().split())
    check(len(removed)==213,'Замены в области PS')
    previous = set()
    names = {n[1]:n[2] for n in get(native,'net')}
    for kind,count in [('via',1637),('segment',7108)]:
        a,b = objects(old,kind),objects(native,kind)
        check(len(a)==count,kind)
        previous.update(a)
        for i,v in a.items():
            if i in removed:
                check(i not in b and names[get(v,'net')[0][1]] in CHANGES|DEBUG, i)
                removed.remove(i)
            else:
                check(v==b.get(i),'Изменена медь '+i)
        for i in b.keys()-a.keys():
            n = names[get(b[i],'net')[0][1]]
            check(n in NETS|CHANGES|DEBUG, n)
    check(not removed,'Список замен')
    remaining = set(map(uid,board.GetTracks()))
    check(all(i not in remaining for z,i in contacts(before)-contacts(board)),'Потерян контакт полигона')
    check(before.GetConnectivity().GetUnconnectedCount(False)==422 and
          board.GetConnectivity().GetUnconnectedCount(False)==357,'Баланс связности памяти')
    dfm(board,out,previous,'boot-routing',103)
    print('PASS — все прежние зоны, 634 компонента и медь за пределами списка замен сохранены.')
    return prior


def verify_boot(board, out, amd):
    pads, tracks = defaultdict(list), defaultdict(list)
    for p in board.GetPads():
        if p.GetNumber():
            pads[p.GetNetname()].append(p)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    zones = {z.GetZoneName():z for z in board.Zones()}
    refs = set('U40 U41 J4 JP1'.split()) | {f'R{i}' for i in [*range(5,12),*range(540,547)]}
    refs.update(f'C{i}' for i in range(830,834))
    rails = {'GND':['GND-L2'], '+3V3_MIO':['Zynq-MIO-L3','Boot-MIO-L6']}
    supply = []
    for n, names in rails.items():
        anchors = [plane_anchors(board,zones[z],tracks[n]) for z in names]
        if len(anchors)>1:
            check(len(anchors[0]&anchors[1])>=2,'Переходы между L3 и L6')
        for p in pads[n]:
            if name(p).split('.')[0] in refs:
                copper = connected(board,p)
                hits = [z for z,ids in zip(names,anchors) if ids & copper]
                check(hits, 'Питание '+name(p))
                supply.append((n,name(p),*k.ToMM(p.GetPosition()),' '.join(hits)))
    check(len(supply)==32 and sum(row[1]=='J4.9' for row in supply)==4,'Площадки питания')
    table(out/'boot-supply.csv','net pad x_mm y_mm zone',sorted(supply))
    por = pads['PS_POR_B']
    check({name(p) for p in por}==set('U1.C7 U36.1 TP40.1 R442.2 U40.3'.split()) and
          connected(board,por[0])==set(map(uid,por+tracks['PS_POR_B'])),'Сброс Flash')
    for num in [*range(5,12),*range(540,547)]:
        fp = board.FindFootprintByReference('R'+str(num))
        expected = '20k' if num<12 else '10k' if num==540 else '0R' if num==541 else '47k'
        check(not fp.IsDNP() and fp.GetValue()==expected, f'R{num}')
    for n in NETS:
        check(tracks[n] and connected(board,pads[n][0])==set(map(uid,pads[n]+tracks[n])), n)
        check(all(t.IsLocked() and (isinstance(t,k.PCB_VIA) or t.GetWidth()==130000)
                  for t in tracks[n]), 'Защита или ширина '+n)
    with (HW/'pinout/mio-assignment.csv').open() as f:
        assignments = {int(row['mio']):row for row in csv.DictReader(f)}
    rows, first = [], {}
    for i,n in MIO.items():
        ball = assignments[i]['ball']
        a,b = amd['010'][ball], amd['020'][ball]
        check(a==b==f'PS_MIO{i}_{500 if i<16 else 501}' and assignments[i]['assigned_signal']==n, n)
        p, = [p for p in pads[n] if name(p)=='U1.'+ball]
        pos = k.ToMM(p.GetPosition())
        holes = {k.ToMM(t.GetPosition()) for t in tracks[n] if isinstance(t,k.PCB_VIA)}
        forward = {k.ToMM(t.GetStart()):k.ToMM(t.GetEnd()) for t in tracks[n]
                   if not isinstance(t,k.PCB_VIA) and t.GetLayer()==k.F_Cu}
        while pos not in holes and pos in forward:
            pos = forward.pop(pos)
        check(pos in holes or (i==8 and not holes and
              math.dist(pos,k.ToMM(board.FindFootprintByReference('R11').FindPadByNumber('1').GetPosition()))<.04), n)
        first[n] = pos if holes else ('','')
        rows.append((i,ball,a,b,n,' '.join(sorted(map(name,pads[n]))),len(holes)))
    table(out/'boot-mio.csv','MIO ball AMD010 AMD020 net pads vias',sorted(rows))
    table(out/'boot-returns.csv','net x_mm y_mm GND_mm',sorted(
        (n,*k.ToMM(v.GetPosition()),round(min(math.dist(k.ToMM(v.GetPosition()),k.ToMM(g.GetPosition()))
        for g in tracks['GND'] if isinstance(g,k.PCB_VIA)),5)) for n in NETS
        for v in tracks[n] if isinstance(v,k.PCB_VIA)))
    print('PASS — 14 общих MIO, Flash, SD0, подтяжки, JP1, защита, экран, питание и сброс.')
    timing(board,out)
    return NETS, {'BOOT_VMODE1'}, first


def measure(board, pads, tracks, source, sink):
    """Путь между площадками с разбиением дорожек в точках подключения ветвей."""
    net = pads[source].GetNetname()
    check(net==pads[sink].GetNetname(), source)
    points, graph = defaultdict(set), defaultdict(dict)
    holes, segments = [], []
    for t in tracks[net]:
        if isinstance(t,k.PCB_VIA):
            holes.append(k.ToMM(t.GetPosition()))
        else:
            layer = LAYERS[t.GetLayerName()]
            a,b = k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
            points[layer].update((a,b))
            segments.append((layer,a,b))

    def link(a,b,xy,z,ps):
        graph[a][b] = graph[b][a] = (xy,z,ps)

    # Предварительный Regular 2, модель проводников из fifo_model.py.
    depths_mm = depths(*STACKS[2])
    for layer,a,b in segments:
        lands = sorted((math.dist(a,p),p) for p in points[layer]
                       if abs(math.dist(a,p)+math.dist(p,b)-math.dist(a,b)) < 1e-8)
        for (_,p),(_,q) in zip(lands,lands[1:]):
            length = math.dist(p,q)
            link((layer,p),(layer,q),length,0,length*(6.15238 if layer in (0,9) else 7.19268))
    for p in holes:
        layers = sorted(layer for layer,pp in points.items() if p in pp)
        check(len(layers)>=2,f'Висячий переход {net} {p}')
        for a,b in zip(layers,layers[1:]):
            height = depths_mm[b]-depths_mm[a]
            link((a,p),(b,p),0,height,height*math.sqrt(4.6)/.299792458)

    def closest(pin):
        p = pads[pin]
        layer = 9 if p.IsOnLayer(k.B_Cu) else 0
        dist,point = min((math.dist(k.ToMM(p.GetPosition()),v),v) for v in points[layer])
        check(dist<.04,'Окончание трассы '+pin)
        return layer,point

    start = closest(source)
    todo, parents = [start], {start:None}
    totals = {start:(0.,0.,0.)}
    while todo:
        node = todo.pop()
        for nxt,cost in graph[node].items():
            if nxt==parents[node]:
                continue
            check(nxt not in parents, 'Петля '+net)
            parents[nxt] = node
            totals[nxt] = tuple(a+b for a,b in zip(totals[node],cost))
            todo.append(nxt)
    check(len(parents)==len(graph), 'Изолированный отрезок '+net)
    end = closest(sink)
    path = set()
    node = end
    while node:
        path.add(node)
        node = parents[node]
    branches = []
    for ref,p in sorted(pads.items()):
        if ref in (source,sink) or p.GetNetname()!=net:
            continue
        node = closest(ref)
        length = 0.
        while node not in path:
            length += graph[node][parents[node]][0]
            node = parents[node]
        branches.append(f'{ref}={length:.3f}')
    return (*totals[end], ' '.join(branches))


def timing(board,out):
    pads = {name(p):p for p in board.GetPads() if p.GetNumber()}
    tracks = defaultdict(list)
    for t in board.GetTracks():
        tracks[t.GetNetname()].append(t)
    endpoints = {}
    endpoints.update({1:'U40.7',6:'U40.16',7:'R10.1',8:'R11.1',40:'R541.1',41:'J4.3'})
    endpoints.update({i+2:'U40.'+str(v) for i,v in enumerate([15,8,9,1])})
    endpoints.update({i+42:'J4.'+str(v) for i,v in enumerate([7,8,1,2])})
    results, rows = {},[]
    for i,net in MIO.items():
        pin, = [ref for ref,p in pads.items() if ref.startswith('U1.') and p.GetNetname()==net]
        sink = endpoints[i]
        xy,z,ps,branches = measure(board,pads,tracks,pin,sink)
        if i==40:
            card,cz,cp,branches = measure(board,pads,tracks,'R541.2','J4.5')
            span = math.dist(*(k.ToMM(pads['R541.'+j].GetPosition()) for j in ('1','2')))
            print(f'R541 — до резистора {xy:.3f} мм, после {card:.3f} мм, между центрами {span:.3f} мм.')
            xy,z,ps,sink = xy+card,z+cz,ps+cp+span*6.15238,'J4.5'
        results[i] = ps
        if i==8:
            check(xy+z<10,'Длина до R11')
        rows.append([i,net,pin,sink,round(xy,5),round(z,5),round(ps,3),branches])
    for row in rows:
        i = row[0]
        if i in (7,8):
            row.append('')
            continue
        d = results[i]-results[6 if i<=6 else 40]
        row.append(round(d,3))
        if i not in (6,40):
            check(abs(d)<50 if i<6 else 50<=d<=200, f'Оценка платы {row[1]} {d:.2f} пс')
    table(out/'boot-delay.csv','MIO net from to xy_copper_mm z_mm estimated_ps taps_xy_mm delta_clk_ps',sorted(rows))
    print('ОЦЕНКА — разности задержек на плате в окнах UG933. Корпуса и SI требуют проверки.')
