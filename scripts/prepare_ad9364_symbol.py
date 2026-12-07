#!/usr/bin/env python3
"""Staged144-ball symbol from AD9364 RevC Fig2/Table13; footprint gate deliberately open."""
from pathlib import Path
import csv,json,re
from sexpr import Q,save
P=Path(__file__).resolve().parents[1]
rows={
'A':'VSSA VSSA NC VSSA VSSA VSSA VDDA1P3_RX_TX VDDA1P3_RX_TX VDDA1P3_RX_TX VDDA1P3_RX_TX VDDA1P1_TX_VCO TX_EXT_LO_IN',
'B':'VSSA VSSA AUXDAC1 GPO_3 GPO_2 GPO_1 GPO_0 VDD_GPO VDDA1P3_TX_LO VDDA1P3_TX_VCO_LDO TX_VCO_LDO_OUT VSSA',
'C':'VSSA VSSA AUXDAC2 TEST/ENABLE CTRL_IN0 CTRL_IN1 VSSA VSSA VSSA VSSA VSSA VSSA',
'D':'VSSA VDDA1P3_RX_RF VDDA1P3_RX_TX CTRL_OUT0 CTRL_IN3 CTRL_IN2 P0_D9/TX_D4_P P0_D7/TX_D3_P P0_D5/TX_D2_P P0_D3/TX_D1_P P0_D1/TX_D0_P VSSD',
'E':'VSSA VDDA1P3_RX_LO VDDA1P3_TX_LO_BUFFER CTRL_OUT1 CTRL_OUT2 CTRL_OUT3 P0_D11/TX_D5_P P0_D8/TX_D4_N P0_D6/TX_D3_N P0_D4/TX_D2_N P0_D2/TX_D1_N P0_D0/TX_D0_N',
'F':'VSSA VDDA1P3_RX_VCO_LDO VSSA CTRL_OUT6 CTRL_OUT5 CTRL_OUT4 VSSD P0_D10/TX_D5_N VSSD FB_CLK_P VSSD VDDD1P3_DIG',
'G':'RX_EXT_LO_IN RX_VCO_LDO_OUT VDDA1P1_RX_VCO CTRL_OUT7 EN_AGC ENABLE RX_FRAME_N RX_FRAME_P TX_FRAME_P FB_CLK_N DATA_CLK_P VSSD',
'H':'RXB_P VSSA VSSA TXNRX SYNC_IN VSSA VSSD P1_D11/RX_D5_P TX_FRAME_N VSSD DATA_CLK_N VDD_INTERFACE',
'J':'RXB_N VSSA VDDA1P3_RX_SYNTH SPI_DI SPI_CLK CLK_OUT P1_D10/RX_D5_N P1_D9/RX_D4_P P1_D7/RX_D3_P P1_D5/RX_D2_P P1_D3/RX_D1_P P1_D1/RX_D0_P',
'K':'RXC_P VSSA VDDA1P3_TX_SYNTH VDDA1P3_BB RESETB SPI_ENB P1_D8/RX_D4_N P1_D6/RX_D3_N P1_D4/RX_D2_N P1_D2/RX_D1_N P1_D0/RX_D0_N VSSD',
'L':'RXC_N VSSA VSSA RBIAS AUXADC SPI_DO VSSA VSSA VSSA VSSA VSSA VSSA',
'M':'RXA_P RXA_N NC VSSA TX_MON VSSA TXA_P TXA_N TXB_P TXB_N XTALP XTALN'}
balls=[]
for row,names in rows.items():
 vals=names.split();assert len(vals)==12
 for i,n in enumerate(vals,1):
  typ='power_in' if n.startswith(('VDD','VSS')) else 'power_out' if n.endswith('LDO_OUT') else 'no_connect' if n=='NC' else 'bidirectional' if n.startswith(('P0_D','P1_D')) else 'output' if n.startswith(('AUXDAC','GPO_','CTRL_OUT','TXA_','TXB_','RX_FRAME','DATA_CLK','CLK_OUT','SPI_DO')) else 'input'
  unit=4 if typ.startswith('power') else 1 if n.startswith(('P0_D','P1_D','RX_FRAME','TX_FRAME','DATA_CLK','FB_CLK')) else 2 if n.startswith(('SPI_','CTRL_','GPO_','EN_','ENABLE','TXNRX','SYNC','RESET','CLK_OUT')) else 3
  balls.append(dict(ball=row+str(i),name=n,pin_type=typ,unit=unit,source='AD9364 RevC Fig2 p11; Table13 pp11-14',status='MANUAL_TRANSCRIPTION; ENDPOINT_CROSSCHECK; LAND_AUDIT_PENDING'))
assert len(balls)==144 and len({b['ball'] for b in balls})==144
with (P/'hardware/pinout/ad9364_bbcz.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=list(balls[0]));w.writeheader();w.writerows(balls)
# Cross-check every already documented radio endpoint against this independent full package transcription.
with (P/'hardware/pinout/ad9364-digital-allocation.csv').open() as f:
 for r in csv.DictReader(f):assert next(b for b in balls if b['ball']==r['ad9364_ball'])['name'].split('/')[0]==r['ad9364_pin']
q=json.dumps;eff='(effects (font (size 1 1)))';name='AD9364BBCZ';s=[f'(kicad_symbol_lib (version 20241209) (generator "rpu-staged") (symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 4 0) {eff}) (property "Value" "{name}" (at 0 1.5 0) {eff}) (property "Footprint" "" (at 0 0 0) {eff}) (property "Datasheet" "https://www.analog.com/media/en/technical-documentation/data-sheets/AD9364.pdf" (at 0 0 0) {eff})']
for unit in range(1,5):
 p=[b for b in balls if b['unit']==unit];half=(len(p)+1)*1.27;s.append(f'(symbol "{name}_{unit}_1" (rectangle (start -35.56 {half}) (end 35.56 {-half}) (stroke (width .254) (type default)) (fill (type background)))')
 for i,b in enumerate(p):
  y=(len(p)-1)*1.27-i*2.54;s.append(f'(pin {b["pin_type"]} line (at -38.1 {y:.4f} 0) (length 2.54) (name {q(b["name"])} {eff}) (number {q(b["ball"])} {eff}))')
 s.append(')')
s.append('))');out=P/'hardware/libraries/symbols/staging';out.mkdir(parents=True,exist_ok=True);(out/'RPU_AD9364.kicad_sym').write_text('\n'.join(s)+'\n')
(P/'docs/validation/task002/ad9364-pin-audit.json').write_text(json.dumps({'package_positions':144,'digital_endpoints_crosschecked':39,'source':'AD9364 RevC Fig2/Table13','footprint_approved':False,'active_library_registered':False,'status':'STAGED_PIN_TRANSCRIPTION_REVIEW; not a complete symbol-footprint approval'},indent=2)+'\n')
print('Staged144-ball AD9364 symbol;39 endpoint cross-checks; footprint blank; not registered/placed.')
