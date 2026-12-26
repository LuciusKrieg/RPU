#!/usr/bin/env python3
"""Автономная карта маршрутов на основе PCB и проверенных длин flyby.csv."""
import argparse
import csv
from collections import defaultdict
from html import escape
from pathlib import Path

import pcbnew as k

BOARD = Path(__file__).resolve().parents[1] / 'hardware/RPU-1.kicad_pcb'
LAYERS = {'F.Cu': 'L1', 'In2.Cu': 'L3', 'In3.Cu': 'L4', 'In5.Cu': 'L6', 'In6.Cu': 'L7', 'In7.Cu': 'L8', 'B.Cu': 'L10'}
COLORS = {'L1': '#aa3258', 'L3': '#bc5500', 'L4': '#137945', 'L6': '#6351ba', 'L7': '#00756e', 'L8': '#13748f', 'L10': '#214fb6'}


def point(p):
    return p.x/1e6, p.y/1e6


def render(folder):
    with (folder / 'flyby.csv').open() as f:
        rows = {r['net']: r for r in csv.DictReader(f)}
    power = {
        'DDR_VREF': 'U33.6 · REFOUT → U1.H6, P6 и U2/U3.H1, M8<p>Расчётное напряжение 0,675 В. C673 и C1–C3 суммарно дают 130 нФ.</p>Участок на L7 у U2 требует проверки шума.',
        '+1V35_DDR': 'U32 → L29 → C664, C665<p>Полигон L7, 82 контакта. Показана фактическая заливка KiCad.</p>VOS идёт к C664, верхнее плечо делителя — к C665.',
        'DDR_VRP': 'U1.H5 → R3 → GND<p>DCI · 80,6 Ом ±1%</p>Целевой импеданс одиночной линии 40 Ом.',
        'DDR_VRN': 'U1.G5 → R4 → +1V35_DDR<p>DCI · 80,6 Ом ±1%</p>Целевой импеданс одиночной линии 40 Ом.',
        'DDR_VTT': 'U33.3 · VO и U33.5 · VOSNS<p>C674–C676 и 24 терминатора R500–R523.</p>Показана выходная цепь. VREF подключена к отдельному выходу.',
    }
    names = list(power) + ['DDR_CK_P', 'DDR_CK_N'] + [n for n in rows if not n.startswith('DDR_CK_')]
    board = k.LoadBoard(str(BOARD))
    items = defaultdict(list)
    plane = next(z for z in board.Zones() if z.GetZoneName() == 'DDR-VDDQ-L7')
    poly = plane.GetFilledPolysList(plane.GetFirstLayer())
    shape = poly.Outline(0)
    vertices = ' '.join('%.4f,%.4f' % point(shape.CPoint(i)) for i in range(shape.PointCount()))
    pads = []
    for pad in board.GetPads():
        ref = pad.GetParentFootprint().GetReference()
        net = pad.GetNetname()
        if ref not in ('U1', 'U2', 'U3', 'U32', 'U33', 'R3', 'R4', 'L29') and net not in names:
            continue
        x, y = point(pad.GetPosition())
        if x < 138 or not pad.GetNumber():
            continue
        label = escape(ref+'.'+pad.GetNumber())
        pads.append(f'<circle cx="{x}" cy="{y}" r=".18" fill="#d4dfe8"/>')
        if net in names:
            items[net].append(f'<circle cx="{x}" cy="{y}" r=".255" fill="#0c253a"><title>{label}</title></circle>')
    for item in board.GetTracks():
        n = item.GetNetname()
        if n not in names:
            continue
        x, y = point(item.GetStart())
        if isinstance(item, k.PCB_VIA):
            items[n].append(f'<circle cx="{x}" cy="{y}" r=".17" fill="white" stroke="#142942" stroke-width=".08"/>')
        else:
            layer = LAYERS[item.GetLayerName()]
            u, v = point(item.GetEnd())
            items[n].insert(0, f'<path d="M{x} {y}L{u} {v}" stroke="{COLORS[layer]}" '
                            f'stroke-width="{item.GetWidth()/1e6}" stroke-linecap="round"><title>{n} · {layer}</title></path>')
    items['+1V35_DDR'].insert(0, f'<polygon points="{vertices}" fill="#00958a" fill-rule="evenodd" opacity=".27"/>')
    body, panels, css, inputs, groups = [], [], [], [], []
    for i, n in enumerate(names):
        assert items[n], n
        inputs.append(f'<input type="radio" name="net" id="n{i}" {"checked" if not i else ""}>')
        css.append(f'#n{i}:checked~main .s{i}{{display:block}}#n{i}:checked~nav label[for=n{i}]{{background:#163958;color:white}}'
                   f'#n{i}:focus-visible~nav label[for=n{i}]{{outline:3px solid orange}}')
        body.append(f'<label for="n{i}">{n[4:] if n.startswith("DDR_") else "1,35 В"}</label>')
        groups.append(f'<g class="s{i}">' + ''.join(items[n]) + '</g>')
        if n in power:
            panels.append(f'<aside class="s{i}"><h2>{n}</h2>{power[n]}</aside>')
            continue
        r = rows[n]
        panel = [f'<aside class="s{i}"><h2>{n}</h2><code>{r["AMD_010_020"]}</code><p>']
        for ref in ('U1', 'U2', 'U3'):
            panel.append(f'{ref}.{r[ref+"_pin"]} → ')
        panel.append(r['end']+'</p><table>')
        for tag in ('TL0', 'TL1', 'TL2'):
            layers = r[tag+('_layers' if tag == 'TL2' else '_layer')].split('+')
            layer = ' + '.join(LAYERS[l] for l in layers)
            panel.append(f'<tr><td>{tag}</td><td>{layer}</td><td>{float(r[tag+"_mm"]):.3f} мм</td></tr>')
        panel.append('</table><h3>От U1 до площадки</h3><table><tr><th></th><th>мм</th><th>Δ с CK, мм</th></tr>')
        for ref in ('U2', 'U3'):
            delta = r['delta_'+ref+'_vs_CK_mm']
            dev = f'{float(delta):+.3f}' if delta and abs(float(delta)) >= .0005 else ('0.000' if delta else '—')
            panel.append(f'<tr><td>{ref}</td><td>{float(r["to_"+ref+"_mm"]):.3f}</td><td>{dev}</td></tr>')
        panels.append(''.join(panel)+'</table></aside>')
    legend = ''.join(f'<b style="color:{color}">━ {l}</b> ' for l, color in COLORS.items())
    doc = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>RPU-D1 · DDR3L · Питание и Fly-by</title><style>
*{box-sizing:border-box}body{max-width:1260px;margin:auto;padding:20px;background:#eff4f8;color:#152f46;font:15px/1.5 system-ui,sans-serif}
h1,h2{font-size:21px;margin:0 0 8px}h3{font-size:15px}p{margin:12px 0}main{display:grid;grid-template-columns:1fr 320px;gap:12px}
input{position:absolute;opacity:0}nav{display:flex;flex-wrap:wrap;gap:5px;margin:12px 0}label{cursor:pointer;padding:4px 11px;background:white;border-radius:4px}
label:hover{box-shadow:inset 0 0 0 1px #3573a3}aside,section{background:white;border-radius:10px;padding:15px}section{padding:10px 15px}
aside,svg g{display:none}svg{width:100%;max-height:62vh}b{margin-right:8px}table{width:100%;font-variant-numeric:tabular-nums}td,th{padding:5px;text-align:right;border-bottom:1px solid #e3eaf0}
td:first-child{text-align:left}code{color:#226085}text{font-size:.76px;fill:#587088}footer{margin-top:16px}
@media(max-width:820px){main{grid-template-columns:1fr}}
""" + ''.join(css) + """</style><body><h1>RPU-D1　/　DDR3L · Питание и Fly-by</h1>
Выберите цепь. Вид сверху, все сигнальные слои совмещены. Чёрные точки обозначают площадки, белые — переходы.
""" + ''.join(inputs) + '<nav>' + ''.join(body) + '</nav><main><section>' + legend + """
<svg viewBox="136 98 43 43" role="img" aria-label="Маршрут выбранной цепи">
<text x="139" y="106.5">U1 · Zynq</text><text x="151" y="99.55">R500–R523</text>
<text x="166.3" y="112">U3</text><text x="166.3" y="123">U2</text><text x="175" y="107">U33</text><text x="169" y="139">U32 · 1,35 В</text>
""" + ''.join(pads+groups) + '</svg></section>' + ''.join(panels) + """</main>
<footer>Длины в плоскости платы. Переходы по толщине и задержки корпусов не включены. Временное согласование остаётся открытым.
<a href="DDR-power.pdf">Медь по слоям</a> · <a href="flyby.csv">Длины</a> · <a href="supply.csv">Питание</a></footer></body></html>"""
    (folder / 'flyby.html').write_text(doc)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    render(parser.parse_args().folder)
