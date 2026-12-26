#!/usr/bin/env python3
"""Автономная карта FIFO для проверки слоёв, выводов, длин и оценок задержки."""
import csv
import json
import gzip
import tempfile
import sys
from pathlib import Path
import pcbnew as k

LAYERS = {'F.Cu':1, 'In2.Cu':3, 'In3.Cu':4, 'In5.Cu':6, 'In7.Cu':8, 'B.Cu':10}


def build(folder):
    ref = Path(__file__).resolve().parents[1] / "docs/validation"

    def read(file, source=folder):
        with (source/file).open() as f:
            return {r['net']:r for r in csv.DictReader(f)}

    nets = read('fifo.csv')
    delay = read('fifo-delay.csv')
    base = read('fifo-delay.csv', ref/'fifo')
    for n,r in nets.items():
        r.update(delay[n])
        r.update(lines=[],pads=[],holes=[],before=base[n])
        r['before']['lines'] = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/'old.kicad_pcb'
        path.write_bytes(gzip.decompress((ref/'fifo-timing/before.kicad_pcb.gz').read_bytes()))
        old = k.LoadBoard(str(path))
        for t in old.GetTracks():
            n = t.GetNetname()
            if n in nets and not isinstance(t,k.PCB_VIA):
                nets[n]['before']['lines'].append([LAYERS[t.GetLayerName()],*k.ToMM(t.GetStart()),*k.ToMM(t.GetEnd())])
    pcb = k.LoadBoard(str(Path(__file__).resolve().parents[1]/'hardware/RPU-1.kicad_pcb'))
    for t in pcb.GetTracks():
        n = t.GetNetname()
        if n not in nets:
            continue
        if isinstance(t,k.PCB_VIA):
            nets[n]['holes'].append(k.ToMM(t.GetPosition()))
        else:
            nets[n]['lines'].append([LAYERS[t.GetLayerName()],*k.ToMM(t.GetStart()),*k.ToMM(t.GetEnd())])
    lands, ground = [], []
    for p in pcb.GetPads():
        ref = p.GetParentFootprint().GetReference()
        if ref not in ('U8','U1','R207','R208','R209'):
            continue
        x,y = k.ToMM(p.GetPosition())
        if x>153.5 or y>120.5:
            continue
        box = p.GetBoundingBox()
        w,h = k.ToMM(box.GetSize())
        dest = nets[p.GetNetname()]['pads'] if p.GetNetname() in nets else lands
        dest.append([x,y,w,h,ref+'.'+p.GetNumber(),ref=='U1'])
    for t in pcb.GetTracks():
        if isinstance(t,k.PCB_VIA) and t.GetNetname()=='GND':
            x,y = k.ToMM(t.GetPosition())
            if 127<x<154 and 85<y<121:
                ground.append([x,y])
    payload = json.dumps([nets,lands,ground],separators=(',',':'))
    (folder/'fifo.html').write_text(PAGE.replace('@@DATA@@',payload))


PAGE = """<!DOCTYPE html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RPU-D1 · FIFO</title><style>
*{box-sizing:border-box}body{margin:0;color:#e5edf5;background:#0e1725;font:15px system-ui}
main{max-width:1390px;margin:auto;padding:20px}header,.bar{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
h1{font-size:22px;font-weight:650;margin:0 auto 0 0}p{color:#b4c6da;font-size:14px;line-height:1.55}
button,select{padding:7px 10px;background:#1a293e;border:1px solid #395472;border-radius:6px;color:inherit;cursor:pointer}
button:hover,tr:hover{background:#27405d}button[aria-pressed=true]{background:#325775;border-color:#94bce1}
.grid{display:grid;grid-template-columns:1.1fr 1fr;gap:18px}article,aside{min-width:0}
svg{background:#111e2f;width:100%;height:72vh;border-radius:9px;border:1px solid #2a435e;margin-top:12px}
.scroll{height:63vh;overflow:auto}table{width:100%;border-collapse:collapse;font:13px ui-monospace,monospace;text-align:right}
th{position:sticky;top:0;background:#23374c;color:#cbdced}td,th{padding:8px 6px;border-bottom:1px solid #23374c}
td:first-child,th:first-child{text-align:left}tbody tr{cursor:pointer}tr.current{background:#274b59;color:#8ef4da}
.warn{color:#ffc380}#detail{font-variant-numeric:tabular-nums;padding:13px;background:#1a2e42;border-radius:8px;margin-bottom:8px}
@media(max-width:850px){.grid{grid-template-columns:1fr}svg,.scroll{height:60vh}main{padding:10px}}
</style><main><header><h1>RPU-D1 &nbsp; / &nbsp; FT601Q ↔ Zynq PL</h1>
<span>42 цепи · 1,8 В · CLG400</span></header>
<p>Расчётное время пролёта по плате в пикосекундах. Вид сверху. Выберите цепь в таблице или на плате. Все сигнальные слои показаны в одной проекции. Серые кольца обозначают GND. Соседние трассы других узлов и заливки скрыты.</p>
<div class="bar" style="margin-bottom:14px"><button id="now">После выравнивания</button><button id="then">До выравнивания</button><span id="stats"></span></div>
<div class="grid"><article><div id="layers" class="bar"></div><svg id="map" viewBox="126 84.5 29 37.5"></svg>
<div class="bar"><button id="whole">Вся шина</button><button id="u1">U1 · BGA</button><button id="u8">U8 · QFN</button><button id="clock">Выделить CLK</button></div></article>
<aside><div id="detail"></div><div class="bar"><select id="sort"><option value="net">По группам</option><option value="xy_mm">По длине</option>
<option value="delta_CLK_ps">По задержке</option><option value="vias">По числу переходов</option></select><button id="earlier">Раньше CLK до правки</button></div>
<div class="scroll"><table><thead><tr><th>Цепь</th><th>U8</th><th>U1</th><th>мм</th><th>До</th><th>После</th><th>Δ CLK</th></tr></thead><tbody id="rows"></tbody></table></div></aside></div>
<p>Длина учитывает плоские участки U1–U8 без отвода подтяжки. В столбцах «До» и «После» указано время пролёта в пс. Длина, рисунок меди и Δ CLK соответствуют выбранной версии. Δ CLK — оценка времени пролёта относительно CLK с учётом длины по высоте. Отрицательная разность выделена оранжевым. Переходные процессы, нагрузка, взаимное влияние, корпуса и внутренние задержки не моделируются.</p></main>
<script>
const [nets,lands,ground]=@@DATA@@, el=s=>document.getElementById(s);
const colors={1:'#ff8b79',3:'#70e2ff',4:'#cc9df9',6:'#ffe27c',8:'#8de6b5',10:'#8aaafa'};
let layer=0,active='FIFO_DATA_31',early=false,prior=false;
function pad([x,y,w,h,label,ball]){
 return '<rect x="'+(x-w/2)+'" y="'+(y-h/2)+'" rx="'+(ball?w/2:.03)+'" width="'+w+'" height="'+h+'"><title>'+label+'</title></rect>'
}
function circle([x,y]){return '<circle cx="'+x+'" cy="'+y+'" r=".145" stroke-width=".104" fill="#111e2f"/>'}
function render(){
 const view=r=>prior?r.before:r;
 const data=Object.values(nets).filter(r=>/^FIFO_(DATA|BE)_/.test(r.net)).map(view);
 const times=data.map(r=>Number(r.flight_ps));
 const spread=Math.max(...times)-Math.min(...times);
 el('stats').textContent='Разброс DATA и BE '+spread.toFixed(1)+' пс · раньше CLK '+data.filter(r=>r.delta_CLK_ps<0).length+' из 36';
 el('then').setAttribute('aria-pressed',prior);
 el('now').setAttribute('aria-pressed',!prior);
 el('layers').innerHTML=[0,1,3,4,6,8,10].map(i=>'<button data-l="'+i+'" style="color:'+(colors[i]||'white')+'" aria-pressed="'+(i===layer)+'">'+(i?'L'+i:'Все')+'</button>').join('');
 let html='<g fill="#31465e">'+lands.map(pad).join('')+'</g><g stroke="#586b7f">'+ground.map(circle).join('')+'</g>';
 const keys=Object.keys(nets).filter(n=>n!==active);if(active)keys.push(active);
 for(const n of keys){
  const r=nets[n], chosen=n===active, ink=chosen?'#f8fffb':'#8ba2b8';
  html+='<g data-n="'+n+'" style="cursor:pointer" opacity="'+(!active||chosen?1:.21)+'"><title>'+n+'</title>';
  for(const [l,x,y,u,v] of view(r).lines)if(!layer||layer===l)
   html+='<path d="M'+x+' '+y+'L'+u+' '+v+'" stroke="'+colors[l]+'" stroke-width=".13" stroke-linecap="round"/>';
  html+='<g fill="'+ink+'">'+r.pads.map(pad).join('')+'</g><g stroke="'+ink+'">'+r.holes.map(circle).join('')+'</g></g>';
 }
 el('map').innerHTML=html;
 const sort=el('sort').value;
 let entries=Object.values(nets).filter(r=>!early||Number(r.before.delta_CLK_ps)<0);
 if(sort!=='net')entries.sort((a,b)=>sort==='vias'?a.vias-b.vias:view(a)[sort]-view(b)[sort]);
 const number=val=>Number(val).toFixed(1);
 el('rows').innerHTML=entries.map(r=>{
  const v=view(r), delta=Number(v.delta_CLK_ps);
  const cell=old=>'<td style="color:'+(old===prior?'#8ef4da':'#b4c6da')+'">'+number((old?r.before:r).flight_ps)+'</td>';
  return '<tr tabindex="0" data-n="'+r.net+'" class="'+(r.net===active?'current':'')+'"><td>'+r.net.slice(5)+'</td><td>'+r.U8+'</td><td>'+r.U1+'</td><td>'+Number(v.xy_mm).toFixed(2)+'</td>'+cell(true)+cell(false)+'<td class="'+(delta<0?'warn':'')+'">'+number(delta)+'</td></tr>';
 }).join('');
 const r=nets[active];
 el('detail').textContent=r?active+' · U8.'+r.U8+' ↔ U1.'+r.U1+' · '+r.AMD020+' · '+r.vias+' пер. · '+number(r.before.flight_ps)+' → '+number(r.flight_ps)+' пс'+(Number(r.stub_mm)?' · отвод '+Number(r.stub_mm).toFixed(2)+' мм':''):'Все цепи · XC7Z010 / XC7Z020';
 el('earlier').setAttribute('aria-pressed',early);
}
el('then').onclick=()=>{prior=true;render()};
el('now').onclick=()=>{prior=false;render()};
function pick(e){const g=e.target.closest('[data-n]');if(g){active=g.dataset.n;render()}}
el('rows').onclick=el('map').onclick=pick;el('rows').onkeydown=e=>{if(e.key==='Enter')pick(e)};
el('layers').onclick=e=>{if(e.target.dataset.l){layer=Number(e.target.dataset.l);render()}};
el('sort').onchange=render;el('earlier').onclick=()=>{early=!early;if(early)active='FIFO_DATA_31';render()};
el('whole').onclick=()=>{el('map').setAttribute('viewBox','126 84.5 29 37.5');active='';layer=0;early=false;render()};
el('u1').onclick=()=>el('map').setAttribute('viewBox','130.4 108.2 9.5 12.5');
el('u8').onclick=()=>el('map').setAttribute('viewBox','139 86 15 18');
el('clock').onclick=()=>{active='FIFO_CLK';early=false;layer=0;render()};render()
</script></html>"""


if __name__=='__main__':
    build(Path(sys.argv[1]))
