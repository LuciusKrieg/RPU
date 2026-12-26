#!/usr/bin/env python3
"""Автономная карта USB 3.0 Gen 1 из нативной платы и отчётов validate_usb3."""
import argparse
import csv
from html import escape
from pathlib import Path
import pcbnew as k

PCB=Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'
VIEWS=[
    ('Все пары','143 85 55 21',''),
    ('CC1 · порт C','166 89 31 16','TX1 RX1 MX_TX UP_TX UP_RX'),
    ('CC2 · порт B','166 89 31 16','TX2 RX2 MX_TX UP_TX UP_RX'),
    ('J3 ↔ U9','184 93.8 12.5 9.4','TX1 TX2 RX1 RX2'),
    ('U9 ↔ U5','172 94 16 8.6','UP_TX MX_TX UP_RX'),
    ('U5 · выходы','165 89 15 13',''),
    ('U5 → FT601Q','149 86 26 12','H_TX FT_RX'),
    ('FT601Q → U5','149 88 26 12','FT_TX H_RX'),
    ('U8 · выходы','151 90.5 7 6.5','FT_TX H_RX H_TX FT_RX')]
LAYERS={'F.Cu':1,'In2.Cu':3,'In7.Cu':8,'B.Cu':10}
COLORS={'P':'#037c78','N':'#d34137'}
LABELS={'J3':(195.35,98.8),'U9':(186.35,95.3),'U5':(169.85,98.4),'U8':(149.3,96)}
TITLES=['USB5744 → J3 · CC1','J3 → USB5744 · CC1','USB5744 → J3 · CC2','J3 → USB5744 · CC2',
        'USB5744 → FT601Q','FT601Q → USB5744']


def draw(out):
    def read(file):
        with (out/file).open() as f:
            return list(csv.DictReader(f))
    nets={r['net']:r for r in read('ss-nets.csv')}
    links=read('ss-links.csv')
    assert len(nets)==22 and len(links)==6
    board=k.LoadBoard(str(PCB))
    elements=[]
    def group(n):
        return n.split('/')[-1][:-2] if n in nets else ''
    for pad in board.GetPads():
        ref=pad.GetParentFootprint().GetReference()
        if ref not in LABELS and ref not in ('C400','C401','C402','C403','C420','C421'):continue
        n=pad.GetNetname()
        if not pad.GetNumber():continue
        box=pad.GetBoundingBox()
        x,y=k.ToMM(box.GetOrigin())
        w,h=k.ToMM(box.GetSize())
        r=w/2 if pad.GetShape()==k.PAD_SHAPE_CIRCLE else .035
        color=COLORS[n[-1]] if n in nets else '#dde5ed'
        elements.append(f'<rect data-pair="{group(n)}" x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"><title>{ref}.{pad.GetNumber()} · {escape(n)}</title></rect>')
    markers=[]
    for t in board.GetTracks():
        n=t.GetNetname()
        if isinstance(t,k.PCB_VIA):
            x,y=k.ToMM(t.GetPosition())
            if not (144<x<197 and 85<y<105):continue
            if n=='GND':
                elements.append(f'<circle class="gnd" cx="{x}" cy="{y}" r=".18" fill="#9cadc2"><title>GND · {x} / {y}</title></circle>')
            elif n in nets:
                markers.append(f'<circle data-pair="{group(n)}" cx="{x}" cy="{y}" r=".16" stroke="{COLORS[n[-1]]}" stroke-width=".08" fill="white"><title>{n} · {x} / {y}</title></circle>')
        elif n in nets:
            layer=LAYERS[t.GetLayerName()]
            x,y=k.ToMM(t.GetStart())
            u,v=k.ToMM(t.GetEnd())
            elements.append(f'<path class="l{layer}" data-pair="{group(n)}" d="M{x} {y} L{u} {v}" stroke="{COLORS[n[-1]]}" stroke-width="{t.GetWidth()/1e6}"><title>{n} · L{layer} · {t.GetLength()/1e6:.3f} мм</title></path>')
    for ref,(x,y) in LABELS.items():
        markers.append(f'<text x="{x}" y="{y}" font-size=".78" font-weight="bold" fill="#193450">{ref}</text>')
    buttons=''.join(f'<button data-box="{box}" data-keys="{keys}" aria-pressed="{str(not i).lower()}">{name}</button>' for i,(name,box,keys) in enumerate(VIEWS))
    rows=[]
    for label,r in zip(TITLES,links):
        cells=[label,r['sections']]+[f"{float(r[a]):.4f}".replace('.',',') for a in ('p_mm','n_mm','skew_mm')]
        rows.append('<tr>'+''.join(f'<td>{x}</td>' for x in cells)+'</tr>')
    page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RPU-D1 · USB 3.0</title><style>
body{max-width:1220px;margin:2.5% auto;padding:0 2%;font:15px/1.5 system-ui;color:#162e45;background:#f3f6fa}
h1{font-size:clamp(22px,3vw,34px);line-height:1.15}p{color:#486079}
nav,header{display:flex;flex-wrap:wrap;gap:6px;margin:12px 0}
button{color:#263c52;cursor:pointer;padding:7px 10px;border:1px solid #c8d6e0;border-radius:7px;background:white}
button[aria-pressed=true]{background:#113755;color:white}
input{accent-color:#057c70;margin-left:12px}
svg{display:block;width:100%;height:clamp(300px,52vh,600px);background:white;border:1px solid #c9d6e2;border-radius:12px}
table{width:100%;font-variant-numeric:tabular-nums;border-collapse:collapse;white-space:nowrap}td,th{padding:7px 12px;text-align:right}
tr{border-bottom:1px solid #d6e2eb}td:nth-child(-n+2),th:nth-child(-n+2){text-align:left}th{color:#416078}
td:nth-child(3){color:#037c78}td:nth-child(4){color:#d34137}td:last-child{font-weight:bold}section{overflow:auto}
</style><body><h1>RPU-D1 / USB 3.0 SuperSpeed</h1>
<p>Вид сверху. Выберите участок платы или ориентацию кабеля. Наведите указатель на контакт или дорожку для проверки цепи.</p>
<nav>"""+buttons+"""</nav><header><b style="color:#037c78">● P</b>　<b style="color:#d34137">● N</b>
"""+''.join(f'<label><input type="checkbox" checked value="{k}">{s}</label>' for k,s in [('l1','L1'),('l3','L3'),('l8','L8'),('l10','L10'),('gnd','Переходы GND')])+"""
</header><svg xmlns="http://www.w3.org/2000/svg" viewBox="143 85 55 21" stroke-linecap="round" role="img" aria-label="Маршруты SuperSpeed">
"""+''.join(elements+markers)+"""</svg>
<section><table><thead><tr><th>Направление</th><th>Участки</th><th>P, мм</th><th>N, мм</th><th>Разница, мм</th></tr></thead>
<tbody>"""+''.join(rows)+"""</tbody></table></section>
<p>На карте показаны только трассы SuperSpeed и выбранные площадки. Все сигнальные переходы и контакты остаются видимыми при переключении слоёв. Длины посчитаны по осям меди без корпусов и вертикальных участков. Зазоры проверяйте в KiCad.</p>
<script>
const view=document.querySelector('svg');
document.querySelectorAll('button').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('button').forEach(el=>el.setAttribute('aria-pressed',el===b));
  view.setAttribute('viewBox',b.dataset.box);
  const keys=b.dataset.keys.split(' ');
  view.querySelectorAll('[data-pair]').forEach(el=>{
    el.style.opacity=!b.dataset.keys||!el.dataset.pair||keys.includes(el.dataset.pair)?1:0.08;
  });
});
document.querySelectorAll('input').forEach(c=>c.onchange=()=>{
  view.querySelectorAll('.'+c.value).forEach(el=>el.style.display=c.checked?'':'none');
});
</script></body></html>"""
    (out/'usb3.html').write_text(page)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    draw(parser.parse_args().folder)
