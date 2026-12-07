#!/usr/bin/env python3
"""USB IC pin identity fixtures transcribed from manufacturer pin tables.

This checks identity and geometric invariants, not stencil/process approval.
"""
from pathlib import Path
import sys,json,csv
P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(P/'scripts'))
from sexpr import *
H=P/'hardware';lib=load(H/'libraries/symbols/RPU_USB.kicad_sym')
phy='CLKOUT NXT DATA0 DATA1 DATA2 DATA3 DATA4 REFSEL0 DATA5 DATA6 REFSEL1 NC DATA7 REFSEL2 SPK_L SPK_R CPEN DP DM VDD33 VBAT VBUS ID RBIAS XO REFCLK RESETB VDD18 STP VDD18 DIR VDDIO EPAD'.split()
ft='GND OSCI OSCO VPHY GND REF DM DP VPLL AGND GND VCORE TEST ~{RESET} GND ADBUS0 ADBUS1 ADBUS2 ADBUS3 VCCIO ADBUS4 ADBUS5 ADBUS6 ADBUS7 GND ACBUS0 ACBUS1 ACBUS2 ACBUS3 ACBUS4 VCCIO ACBUS5 ACBUS6 ACBUS7 GND ~{SUSPEND} VCORE BDBUS0 BDBUS1 BDBUS2 BDBUS3 VCCIO BDBUS4 BDBUS5 BDBUS6 BDBUS7 GND BCBUS0 VREGOUT VREGIN GND BCBUS1 BCBUS2 BCBUS3 BCBUS4 VCCIO BCBUS5 BCBUS6 BCBUS7 ~{PWREN} EEDATA EECLK EECS VCORE'.split()
hub='USB2DN_DP1/PRT_DIS_P1 USB2DN_DM1/PRT_DIS_M1 USB3DN_TXDP1 USB3DN_TXDM1 VDD12 USB3DN_RXDP1 USB3DN_RXDM1 USB2DN_DP2/PRT_DIS_P2 USB2DN_DM2/PRT_DIS_M2 USB3DN_TXDP2 USB3DN_TXDM2 VDD12 USB3DN_RXDP2 USB3DN_RXDM2 VDD12 VDD33 USB2DN_DP3/PRT_DIS_P3 USB2DN_DM3/PRT_DIS_M3 USB3DN_TXDP3 USB3DN_TXDM3 VDD12 USB3DN_RXDP3 USB3DN_RXDM3 USB2DN_DP4/PRT_DIS_P4 USB2DN_DM4/PRT_DIS_M4 USB3DN_TXDP4 USB3DN_TXDM4 VDD12 USB3DN_RXDP4 USB3DN_RXDM4 VDD33 PRT_CTL4/GANG_PWR VDD12 PRT_CTL3 PRT_CTL2 PRT_CTL1 VBUS_DET/GPIO16 SPI_CLK/SMCLK/GPIO4 SPI_DO/SMDAT/GPIO5 SPI_DI/CFG_BC_EN/GPIO9 SPI_CE_N/CFG_NON_REM/GPIO7 RESET_N VDD12 VDD33 USB2UP_DP USB2UP_DM USB3UP_TXDP USB3UP_TXDM VDD12 USB3UP_RXDP USB3UP_RXDM ATEST XTALO XTALI/CLK_IN VDD33 RBIAS VSS'.split()
specs=[('USB3320C_EZK',phy,'QFN-32-1EP_5x5mm_P0.5mm_EP3.3x3.3mm','Microchip DS00001792F Table 2-1; EPAD is the unnumbered FLAG represented by pad 33'),('FT2232HL',ft,'LQFP-64_10x10mm_P0.5mm','FT_000061 v2.9 Section 3.1, 64-pin LQFP'),('USB5744_2G',hub,'QFN40P700X700X100-57N','Microchip DS00001855E Table 3-1; VSS exposed pad represented by 57')]
report=[];rows=[]
for name,names,foot,source in specs:
    d=next(x for x in get(lib,'symbol') if x[1]==name);pins={get(x,'number')[0][1]:x for x in walk(d) if x and x[0]=='pin'}
    expected={str(i+1):n for i,n in enumerate(names)};actual={n:str(get(x,'name')[0][1]) for n,x in pins.items()}
    assert actual==expected,(name,actual,expected)
    fp=load(H/'libraries/footprints/RPU_USB.pretty'/str(foot+'.kicad_mod'));pads=[p for p in get(fp,'pad') if p[1]]
    assert {str(p[1]) for p in pads}==set(expected),(name,'pad mismatch')
    one=next(p for p in pads if str(p[1])=='1');assert float(get(one,'at')[0][1])<0 and float(get(one,'at')[0][2])<0
    per_edge,pitch,extent,offset={'USB3320C_EZK':(8,.5,2.4375,1.75),'FT2232HL':(16,.5,5.675,3.75),'USB5744_2G':(14,.4,3.435,2.6)}[name]
    for pad in pads:
        n=int(pad[1]);xx,yy=map(float,get(pad,'at')[0][1:3])
        if n>4*per_edge:assert abs(xx)<1e-6 and abs(yy)<1e-6;continue
        edge,i=divmod(n-1,per_edge)
        ex,ey=[(-extent,-offset+i*pitch),(-offset+i*pitch,extent),(extent,offset-i*pitch),(offset-i*pitch,-extent)][edge]
        assert abs(xx-ex)<1e-6 and abs(yy-ey)<1e-6,(name,n,xx,yy,ex,ey)
    for n,p in pins.items():rows.append([name,n,expected[n],actual[n],p[1],source,'PASS_PIN_IDENTITY_AND_PAD_NUMBER'])
    report.append({'symbol':name,'pins':len(pins),'source':source,'pin_identity':'PASS','pad_number_set':'PASS','pin1_position':'top-left edge / counterclockwise perimeter, PASS','manufacturing_signoff':'OPEN: manufacturer land-pattern comparison, paste/mask/vias and assembler approval are separate from pin identity'})
assert len(phy)==33 and len(ft)==64 and len(hub)==57
out=P/'docs/validation/usb-sheet'
(out/'component-audit.json').write_text(json.dumps(report,indent=2)+'\n')
with (out/'ic-pin-comparison.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['component','pin','expected_name','symbol_name','electrical_type','source','status']);w.writerows(rows)
print('PASS: 154 USB IC pin identities and matching footprint pad-number sets; mechanical/process sign-off remains OPEN.')
