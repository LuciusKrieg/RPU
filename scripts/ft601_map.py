#!/usr/bin/env python3
"""Автономная карта питания, RREF и кварца U8. Слои показаны сверху."""
import argparse
import csv
from html import escape
from pathlib import Path
import pcbnew as k

PCB = Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'
COLORS = {'FT_CORE':'#a74617','+1V8_PL_IO':'#1947b3','+3V3_P1':'#8553bb',
          'FT_XI':'#057764','FT_XO':'#bf315b','FT_RREF':'#966500','GND':'#78909d'}
VIEWS = [
    ('U8 · сверху','139.6 86.9 21 17','1'),
    ('U8 · снизу','139.6 86.9 21 17','10'),
    ('Кварц и RREF','151.4 94.7 9 8.7','1'),
    ('Выход DV10','146 87 8.5 9','1 10'),
    ('FT_CORE · L4','139.6 86.9 21 17','4 1 10'),
    ('VCCIO · L6','139.6 86.9 21 17','6 1 10')]
LABELS = {'C404':(153.92,101.98),'C405':(155.53,99.14),'C406':(153.26,99.93),
          'C407':(154.28,97.61),'C408':(153.92,96.59),'C409':(153.76,88.82),
          'C410':(146.97,102.10),'C411':(147,88.48),'C412':(141.39,90.88),
          'C413':(141.65,95.25),'C414':(146.17,102.16),'C415':(143.16,102.15),
          'C416':(154.06,94.82),'C417':(154.06,93.62),'C418':(149,88.48),
          'C419':(152.77,87.82),'R203':(154.19,95.58),'Y4':(157.69,99.36),
          'R207':(148.52,99.01),'R208':(147.2,99.01),'R209':(149.2,102.54),
          'R202':(148.13,103.58)}


def draw(out):
    board = k.LoadBoard(str(PCB))
    def rows(file):
        with (out/file).open() as f:
            return list(csv.DictReader(f))

    pads = rows('ft-pads.csv')
    refs = {p['contact'].split('.')[0] for p in pads}
    assert len(pads)==62 and refs==set(LABELS)|{'U8'}
    svg = []
    def color(n):
        return COLORS.get(n.split('/')[-1],'#c9d4df')

    def text(x,y,label,size=.30):
        return (f'<text x="{x}" y="{y}" text-anchor="middle" font-family="DejaVu Sans,sans-serif" '
                f'font-size="{size}" font-weight="bold" fill="#133452" stroke="white" '
                f'stroke-width=".065" paint-order="stroke">{label}</text>')

    for z in board.Zones():
        if z.GetZoneName() not in ('FT-core-L4','FT-IO-L6'):
            continue
        ring = z.GetFilledPolysList(z.GetFirstLayer()).Outline(0)
        points = ' '.join('%.5f,%.5f'%k.ToMM(ring.CPoint(i)) for i in range(ring.PointCount()))
        layer = 4 if z.GetFirstLayer()==k.In3_Cu else 6
        svg.append(f'<polygon data-layer="{layer}" points="{points}" fill="{color(z.GetNetname())}" opacity=".21" fill-rule="evenodd"><title>{z.GetZoneName()}</title></polygon>')
    for layer,side in [(10,k.B_Cu),(1,k.F_Cu)]:
        svg.append(f'<g data-layer="{layer}">')
        for t in board.GetTracks():
            n = t.GetNetname()
            if isinstance(t,k.PCB_VIA) or t.GetLayer()!=side or n.split('/')[-1] not in COLORS:
                continue
            x,y = k.ToMM(t.GetStart())
            if not (140<x<160 and 87<y<103.6):
                continue
            u,v = k.ToMM(t.GetEnd())
            svg.append(f'<path d="M{x} {y}L{u} {v}" stroke="{color(n)}" stroke-linecap="round" stroke-width="{t.GetWidth()/1e6}"><title>{escape(n)} · L{layer} · {k.ToMM(t.GetWidth()):.3f} мм</title></path>')
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            if ref not in refs or fp.GetLayer()!=side:
                continue
            for pad in fp.Pads():
                if not pad.GetNumber():
                    continue
                box = pad.GetBoundingBox()
                x,y = k.ToMM(box.GetOrigin())
                w,h = k.ToMM(box.GetSize())
                n = pad.GetNetname()
                opacity = .17 if ref=='U8' and pad.GetNumber()=='77' else .94
                label = escape(f'{ref}.{pad.GetNumber()} {pad.GetPinFunction()} · {n} · {fp.GetValue()}')
                svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx=".025" fill="{color(n)}" opacity="{opacity}"><title>{label}</title></rect>')
            if ref=='Y4':
                svg.append('<rect x="156.09" y="96.69" width="3.2" height="5" fill="none" stroke="#1b3550" stroke-width=".038" stroke-dasharray=".13 .08"/>')
        svg.append('</g>')
    for t in board.GetTracks():
        if not isinstance(t,k.PCB_VIA):
            continue
        x,y = k.ToMM(t.GetPosition())
        if not (140<x<160 and 87<y<103.6):
            continue
        n = t.GetNetname()
        r = (t.GetWidth(k.F_Cu)+t.GetDrillValue())/4e6
        w = (t.GetWidth(k.F_Cu)-t.GetDrillValue())/2e6
        svg.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="white" stroke="{color(n)}" stroke-width="{w}"><title>{escape(n)} · {x} / {y} мм</title></circle>')
    for ref,(x,y) in LABELS.items():
        side = 10 if board.FindFootprintByReference(ref).IsFlipped() else 1
        svg.append(f'<g data-layer="{side}">'+text(x,y,ref)+'</g>')
    svg += [text(148,94.40,'U8',.52),text(148,94.99,'FT601Q-B',.42)]
    buttons = ''.join(f'<button data-box="{box}" data-show="{layers}" aria-pressed="{str(i==0).lower()}">{name}</button>'
                      for i,(name,box,layers) in enumerate(VIEWS))
    legend = ''.join(f'<b style="color:{c}">● {n}</b>' for n,c in COLORS.items())
    table = ''.join(f"<tr><td>{r['net'].split('/')[-1]}</td><td>{r['start']}</td><td>{r['end']}</td><td>{r['mm'].replace('.',',')}</td></tr>" for r in rows('ft-traces.csv'))
    page = """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RPU-D1 · FT601Q</title><style>
body{font:15px/1.5 system-ui;color:#18324c;background:#f2f6fa;max-width:1070px;margin:2% auto;padding:0 2%}
h1{font-size:clamp(23px,3vw,34px);line-height:1.16}nav,section{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0}
button{color:#264766;background:white;border:1px solid #bfccd9;border-radius:8px;padding:8px 13px;cursor:pointer}
button[aria-pressed=true]{color:white;background:#163653}svg{display:block;width:100%;height:clamp(340px,59vh,750px);background:white;border:1px solid #cfdae3;border-radius:12px}
section{font-size:13px;justify-content:center;gap:12px}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:5px;border-bottom:1px solid #ccd8e3}td:last-child,th:last-child{text-align:right}p{color:#486079}
</style><body><h1>RPU-D1 / FT601Q-B</h1>
<p>Все слои показаны сверху. На видах L4 и L6 поверх заливки показаны обе стороны платы. Наведите указатель на элемент для просмотра цепи и номинала.</p>
<nav>"""+buttons+"""</nav><section>"""+legend+"""</section>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="139.6 86.9 21 17" aria-label="Разводка U8">"""+''.join(svg)+"""</svg>
<p>Показаны выбранные цепи U8 и соседние переходы. Серые кольца обозначают другие цепи. Размеры площадок показаны по габаритным прямоугольникам.</p>
<table><thead><tr><th>Цепь</th><th>Начало</th><th>Конец</th><th>Длина, мм</th></tr></thead><tbody>"""+table+"""</tbody></table>
<p>Предварительная разводка. Номиналы C404 и C405 требуют проверки на прототипе.</p>
<script>
const map=document.querySelector('svg'),buttons=document.querySelectorAll('button');
function selectView(button){
  map.setAttribute('viewBox',button.dataset.box);
  const layers=button.dataset.show.split(' ');
  map.querySelectorAll('[data-layer]').forEach(x=>x.style.display=layers.includes(x.dataset.layer)?'':'none');
  buttons.forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
}
buttons.forEach(b=>b.onclick=()=>selectView(b));
selectView(buttons[0]);
</script></body></html>"""
    (out/'ft601.html').write_text(page)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    draw(parser.parse_args().folder)
