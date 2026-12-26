"""Проверки SuperSpeed для validate_fanout.py. Длины в плоскости платы, без корпусов и стволов."""
import csv
import gzip
import math
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import pcbnew as k

from validate_common_io import check
from validate_root import HW, PROJECT, get, load
from validate_aon_reset import name, uid, drill_review
from validate_flyby import connected
from validate_port_control import plane_drills

DATA = PROJECT / 'docs/validation/usb3'
# D+, D− здесь обозначаются P и N согласно именам SuperSpeed.
PAIRS = {
    'TX1': ('U9.15 J3.A2','U9.14 J3.A3',2),
    'RX1': ('J3.B11 U9.13','J3.B10 U9.12',1),
    'TX2': ('U9.19 J3.B2','U9.18 J3.B3',1),
    'RX2': ('J3.A11 U9.17','J3.A10 U9.16',0),
    'UP_TX': ('U5.47 C420.2','U5.48 C421.2',0),
    'MX_TX': ('C420.1 U9.3','C421.1 U9.4',2),
    'UP_RX': ('U9.7 U5.50','U9.8 U5.51',2),
    'H_TX': ('U5.3 C401.1','U5.4 C400.1',1),
    'FT_RX': ('C401.2 U8.35','C400.2 U8.34',1),
    'FT_TX': ('U8.32 C403.2','U8.31 C402.2',0),
    'H_RX': ('C403.1 U5.6','C402.1 U5.7',2),
}
CHANNELS = {
    'CC1_TX': ('UP_TX','MX_TX','TX1'), 'CC1_RX': ('RX1','UP_RX'),
    'CC2_TX': ('UP_TX','MX_TX','TX2'), 'CC2_RX': ('RX2','UP_RX'),
    'P1_TX': ('H_TX','FT_RX'), 'P1_RX': ('FT_TX','H_RX'),
}
LAYERS = {'F.Cu':2, 'In2.Cu':2, 'In7.Cu':9, 'B.Cu':9}
HUB = '+1V2_USB_HUB'


def net(base, pol):
    return '/10_USB/' + ('10A_FIFO/' if base.startswith('FT_') else '') + base + '_' + pol


SIGNALS = {net(base,p) for base in PAIRS for p in 'PN'}


def write(file, fields, rows):
    with file.open('w', newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(fields.split())
        writer.writerows(rows)


def unchanged(now, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        pcb=Path(tmp)/'before.kicad_pcb'
        pcb.write_bytes(gzip.decompress((DATA/'before.kicad_pcb.gz').read_bytes()))
        old=load(pcb)
    check((HW/'RPU-1.kicad_dru').read_bytes().startswith(
        gzip.decompress((DATA/'before.kicad_dru.gz').read_bytes())), 'Потеряны правила до SS')
    for key in ('net','general','setup','layers','gr_arc','gr_line','gr_rect','gr_circle'):
        check(get(now,key)==get(old,key),key)

    def objects(root,kind):
        entries=get(root,kind)
        items={get(t,'uuid')[0][1]:t for t in entries}
        check(len(items)==len(entries), 'UUID '+kind)
        return items

    changes={'C309':(171.87,92.2,0,'F.Cu'), 'C314':(169,96.59,90,'B.Cu'),
             'C400':(167,91.07,180,'B.Cu'), 'C401':(167,90.01,180,'B.Cu'),
             'C402':(154.65,95.18,180,'F.Cu'), 'C403':(154.65,94.12,180,'F.Cu'),
             'C420':(177.51,98.26,180,'F.Cu'), 'C421':(177.51,97.23,180,'F.Cu')}
    before, after=objects(old,'footprint'),objects(now,'footprint')
    check(len(before)==630 and before.keys()==after.keys(),'Состав SS')
    def pads(fp):
        return sorted((p[1:4],get(p,'net'),get(p,'size'),get(p,'uuid')) for p in get(fp,'pad'))
    for key,fp in before.items():
        ref=get(fp,'property')[0][2]
        new=after[key]
        if ref not in changes:
            check(fp==new,ref)
            continue
        target=changes.pop(ref)
        f=board.FindFootprintByReference(ref)
        check((*k.ToMM(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayerName())==target,ref)
        check(fp[1]==new[1] and pads(fp)==pads(new) and
              [r[1:3] for r in get(fp,'property')]==[r[1:3] for r in get(new,'property')],ref)
    check(not changes,'Список перемещений SS')

    def outline(z):
        return [v for v in z if not (isinstance(v,list) and v[0]=='filled_polygon')]
    zones=objects(now,'zone')
    for key,z in objects(old,'zone').items():
        check(outline(z)==outline(zones.pop(key)),'Контур '+key)
    check(len(zones)==5 and all(get(z,'keepout') for z in zones.values()) and
          {get(z,'name')[0][1] for z in zones.values()}=={'SS-'+s for s in 'FT HM UP MX J'.split()},'Области SS')
    nets={n[1]:n[2] for n in get(now,'net')}
    removed={
        'segment':{(173.935,97.7),(189.9,97.525),(153.0375,92.7),(174.48,97.75),
                   (172.48,92.75),(169,94.775),(170.1,94.82),(169,93.225),
                   (171.5,94.065),(174.48,97.45),(171.52,92.75),(171.3,94.82)},
        'via':{(171.52,92.2),(175.135,97.7),(170.1,94.82),(172.48,92.2),(171.3,94.82),
               (153.2875,92.95),(168.25,93.225),(174.73,97.2),(189.15,97.525)}}
    prior=set()
    for kind,count in [('via',1323),('segment',3904)]:
        previous,current=objects(old,kind),objects(now,kind)
        prior.update(previous)
        check(len(previous)==count,'Исходные объекты '+kind)
        for key,t in previous.items():
            if key in current:
                check(t==current.pop(key),'Изменена медь '+key)
                continue
            where=tuple(map(float,get(t,'start' if kind=='segment' else 'at')[0][1:3]))
            check(nets[get(t,'net')[0][1]] in ('GND',HUB) and where in removed[kind], 'Удалена медь '+key)
            removed[kind].remove(where)
        check(not removed[kind],kind)
        added=Counter(nets[get(t,'net')[0][1]] for t in current.values())
        check(set(added)<=SIGNALS|{'GND',HUB},kind)
        check((added['GND'],added[HUB])==((12,1) if kind=='via' else (11,11)), 'Питание '+kind)
    drill_review(board,out,prior)
    plane_drills(board,out,prior)
    for filename in ['plane-drills.csv','drill-review.csv']:
        (out/('ss-'+filename)).write_bytes((out/filename).read_bytes())
    with (out/'drill-review.csv').open() as f:
        check(not list(csv.DictReader(f)), 'Нарушение 10 mil SS')
    print('PASS — все исходные сигнальные трассы сохранены, 622 позиции без изменений, перенесены 8 конденсаторов.')
    return old


def paths(board, out, ground):
    pads,parts=defaultdict(dict),defaultdict(list)
    for p in board.GetPads():
        if p.GetNetname() in SIGNALS:
            pads[p.GetNetname()][name(p)]=p
    for t in board.GetTracks():
        if t.GetNetname() in SIGNALS:
            parts[t.GetNetname()].append(t)
    check(set(parts)==set(pads)==SIGNALS,'Цепи SS')
    zones={z.GetZoneName():z for z in board.Zones()}
    vias,rows,totals=[],[],{}
    planar=set()
    for base,(pos,neg,nv) in PAIRS.items():
        lengths=[]
        for pol,endpoints in zip('PN',(pos,neg)):
            n=net(base,pol)
            pp=pads[n]
            start,end=endpoints.split()
            check(set(pp)=={start,end} and connected(board,pp[start])==set(map(uid,parts[n]+list(pp.values()))),n)
            holes=[k.ToMM(t.GetPosition()) for t in parts[n] if isinstance(t,k.PCB_VIA)]
            check(len(holes)==nv,n)
            if not holes:
                planar.add(n)
            keep=[(v,.50) for v in holes]+[(k.ToMM(p.GetPosition()),p.GetSize().x/2e6+.235)
                    for p in pp.values() if p.GetAttribute()==k.PAD_ATTRIB_PTH]
            deg=Counter()
            length=Counter()
            samples=0
            for t in parts[n]:
                check(t.IsLocked(),n)
                if isinstance(t,k.PCB_VIA):
                    v=k.ToMM(t.GetPosition())
                    near=min(math.dist(v,g) for g in ground)
                    check(near<1.6 and t.GetWidth(k.F_Cu)==404000 and t.GetDrillValue()==200000,n)
                    vias.append((n,*v,round(near,6)))
                    continue
                layer=t.GetLayerName()
                check(layer in LAYERS and t.GetWidth()==(115000 if layer=='In2.Cu' and base!='UP_RX' else 140000),n)
                a,b=k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
                deg.update([a,b])
                size=math.dist(a,b)
                length[layer]+=size
                norm=((a[1]-b[1])/size,(b[0]-a[0])/size)
                zone=zones['GND-L'+str(LAYERS[layer])]
                count=math.ceil(size/.02)
                for i in range(count+1):
                    pt=tuple(x+(y-x)*i/count for x,y in zip(a,b))
                    if any(math.dist(pt,c)<r for c,r in keep):
                        continue
                    for side in (-.5,0,.5):
                        point=k.VECTOR2I(*(round(x*1e6+side*t.GetWidth()*v) for x,v in zip(pt,norm)))
                        check(zone.HitTestFilledArea(zone.GetFirstLayer(),point),f'Нет GND под {n} у {pt}')
                        samples+=1
            tips={k.ToMM(p.GetPosition()) for p in pp.values()}
            check({v for v in deg if deg[v]==1}==tips and max(deg.values())==2 and all(deg[v]==2 for v in holes),
                  'Ответвление '+n)
            total=sum(length.values())
            rows.append((n,start,end,*[round(length[l],6) for l in LAYERS],nv,round(total,6),samples))
            lengths.append(total)
        check(abs(lengths[0]-lengths[1])<.10,base)
        totals[base]=lengths
    def summary(label,chain):
        p,m=[sum(totals[part][i] for part in chain) for i in range(2)]
        check(abs(p-m)<.10 and max(p,m)<100,label)
        return label,' / '.join(chain),round(p,6),round(m,6),round(abs(p-m),6)
    links=[summary(label,chain) for label,chain in CHANNELS.items()]
    write(out/'ss-nets.csv','net start end L1_mm L3_mm L8_mm L10_mm vias length_mm gnd_samples',rows)
    write(out/'ss-vias.csv','net x_mm y_mm nearest_gnd_via_mm',sorted(vias))
    fields='pair sections p_mm n_mm skew_mm'
    write(out/'ss-pairs.csv',fields,[summary(base,[base]) for base in PAIRS])
    write(out/'ss-links.csv',fields,links)
    for link,_,p,m,delta in links:
        print(f'PASS — {link} по меди {p:.4f} / {m:.4f} мм, разбег {delta:.4f} мм.')
    print(f'PASS — 44 контакта SS, {len(vias)} перехода, до GND максимум {max(v[-1] for v in vias):.4f} мм. Земля в {sum(r[-1] for r in rows)} точках.')
    return SIGNALS,planar
