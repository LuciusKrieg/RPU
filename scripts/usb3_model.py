#!/usr/bin/env python3
"""Расчёт однородных сечений USB 3.0 и задержек по длинам из validate_usb3.py."""
import argparse
import csv
from pathlib import Path
from usb2_impedance import impedance

# Сечение, ширина, шаг, расстояние до земли, внутренняя линия, вторая плоскость.
# Смена слоёв, смежные проводники, боковые заливки и потери не моделируются.
PROFILES = [
    ('outer',140,350,85.5,False,False),
    ('L3_VBUS',115,500,130,True,True),
    ('L3_open',140,500,130,True,False),
    ('L8_open',140,410,130,True,False),
    ('L3_VBUS_entry',115,400,130,True,True),
    ('L3_VBUS_void',115,500,130,True,False),
]


def adjacent_fill(out):
    """Участки проекции оси на соседнюю заливку, включая выходы у отверстий.

    Только геометрия L4/L7. Краевые поля, дорожки и стволы здесь не учитываются.
    Основная опора L2/L9 проверяется отдельно в validate_usb3.py.
    """
    import math
    import pcbnew as k

    board=k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'))
    with (out/'ss-nets.csv').open() as f:
        nets={r['net']:r for r in csv.DictReader(f)}
    rows=[]
    for layer,target,col in [(k.In2_Cu,k.In3_Cu,'L3_mm'),(k.In7_Cu,k.In6_Cu,'L8_mm')]:
        zones=[z for z in board.Zones() if z.IsOnLayer(target) and not z.GetIsRuleArea()]
        lengths={n:0. for n in nets}
        for t in board.GetTracks():
            n=t.GetNetname()
            if t.GetLayer()!=layer or n not in nets or isinstance(t,k.PCB_VIA):
                continue
            start,end=k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())
            size=math.dist(start,end)
            lengths[n]+=size
            count=math.ceil(size/.005)

            def point(i):
                return tuple(a+(b-a)*i/count for a,b in zip(start,end))

            previous=None
            for i in range(count+1):
                zone=None
                if i<count:
                    p=k.VECTOR2I(*(round(x*1e6) for x in point(i+.5)))
                    zone=' + '.join(sorted(z.GetZoneName() for z in zones if z.HitTestFilledArea(target,p))) or 'open'
                if zone!=previous:
                    if previous is not None:
                        coords=[round(x,6) for x in (*point(first),*point(i))]
                        rows.append((n,col[:2],board.GetLayerName(target),previous,*coords,round(size*(i-first)/count,6)))
                    previous,first=zone,i
        for n,length in lengths.items():
            if abs(length-float(nets[n][col]))>1e-6:
                raise ValueError(f'Длина {n} на {col} не совпадает с ss-nets.csv')
    with (out/'ss-adjacent.csv').open('w',newline='') as f:
        report=csv.writer(f,lineterminator='\n')
        report.writerow('net layer adjacent_layer fill x0_mm y0_mm x1_mm y1_mm length_mm'.split())
        report.writerows(sorted(rows))


def model(out):
    adjacent_fill(out)
    delay={}
    with (out/'ss-impedance.csv').open('w',newline='') as f:
        csvout=csv.writer(f,lineterminator='\n')
        csvout.writerow('profile width_um gap_um h_um mask_um width_pct mesh_um Zdiff_ohm delay_ps_mm'.split())
        for label,width,pitch,h,inner,cover in PROFILES:
            for percent,mesh in [(100,5),(100,2.5),(90,5),(110,5)]:
                w=width*percent/100
                mask=0 if inner else 15
                z,dt=impedance(w,pitch-w,h,35,inner,cover,mask,mesh)
                csvout.writerow([label,w,pitch-w,h,mask,percent,mesh,round(z,3),round(dt,5)])
                if mesh==2.5:
                    delay[label]=dt
    times={}
    with (out/'ss-nets.csv').open() as f:
        for r in csv.DictReader(f):
            n=r['net'].split('/')[-1]
            profile='L3_open' if n.startswith('UP_RX') else 'L3_VBUS'
            times[n]=(float(r['L1_mm'])+float(r['L10_mm']))*delay['outer'] + (
                float(r['L3_mm'])*delay[profile]+float(r['L8_mm'])*delay['L8_open'])
    with (out/'ss-links.csv').open() as f, (out/'ss-delay.csv').open('w',newline='') as dst:
        csvout=csv.writer(dst,lineterminator='\n')
        csvout.writerow('path p_ps n_ps skew_ps'.split())
        for r in csv.DictReader(f):
            p,n=[sum(times[b+'_'+pol] for b in r['sections'].split(' / ')) for pol in 'PN']
            csvout.writerow([r['pair'],round(p,4),round(n,4),round(abs(p-n),4)])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    model(parser.parse_args().folder)
