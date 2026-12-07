#!/usr/bin/env python3
"""Explicit assumption model, not XPE or measured electrical characterization."""
from pathlib import Path
import csv,json
P=Path(__file__).resolve().parents[1]
modes=['startup','idle','rx','tx','full_duplex','max_dsp','combined_peak']
rails=[('PS core',1.0,[1.2,.55,.9,.9,1.1,1.2,1.5]),('PL core',1.0,[.8,.18,.65,.65,1.0,3.0,4.0]),('BRAM',1.0,[.2,.04,.12,.12,.2,.35,.5]),('PS+PL auxiliary',1.8,[.25,.10,.15,.15,.18,.23,.3]),('DDR3L + PS DDR IO',1.35,[.8,.18,.55,.55,.8,1.1,1.5]),('MIO/config/flash/SD IO',3.3,[.15,.06,.08,.08,.1,.1,.2]),('PL RF/control IO',1.8,[.12,.025,.07,.07,.09,.12,.18]),('RF analog+digital1V3',1.3,[.15,.05,.4,.65,.9,.9,1.2]),('RF interface1V8',1.8,[.04,.025,.06,.06,.09,.09,.12]),('USB PHY total equivalent3V3',3.3,[.12,.09,.10,.10,.10,.10,.13]),('Reference/XADC/PLL equivalent1V8',1.8,[.06,.035,.04,.04,.04,.05,.07]),('DDR VTT equivalent source/sink allowance',.675,[.15,.02,.15,.15,.2,.25,.35])]
with (P/'docs/architecture/power-budget.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['domain','nominal_voltage']+[x+'_A_assumed' for x in modes]);w.writerows([n,v,*a] for n,v,a in rails)
result=[]
for i,mode in enumerate(modes):
 dc=sum(v*a[i] for _,v,a in rails)+.10
 eff=.80 if mode=='combined_peak' else .85
 inp=dc/eff
 result.append(dict(mode=mode,load_W=round(dc,3),assumed_efficiency=eff,input_W=round(inp,3),input_A_at_5V=round(inp/5,3),status='ASSUMED_NOT_MEASURED'))
(P/'docs/validation/task002/power-scenarios.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
