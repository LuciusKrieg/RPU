#!/usr/bin/env python3
"""Rebuild factual package database from AMD text rendered by the web reader."""
from pathlib import Path
import csv,json,re,hashlib,collections
P=Path(__file__).resolve().parents[1]
ROWS='ABCDEFGHJKLMNPRTUVWY'
def read(dev):
 p=P/f'docs/references/xc7z{dev}clg400pkg.web.txt'; out={}
 for line in p.read_text().splitlines():
  f=line.split()
  if len(f)==8 and re.fullmatch('[A-Y][1-9][0-9]?',f[0]):
   assert f[0] not in out
   out[f[0]]=dict(zip(['ball','name','byte','bank','aux','slr','io','nc'],f))
 assert set(out)=={r+str(i) for r in ROWS for i in range(1,21)},f'{dev}: incomplete 400-position map'
 return out
p20,p10=read('020'),read('010')
rx='C20 B20 B19 A20 E17 D18 D19 D20 E18 E19 F16 F17'.split()
tx='M19 M20 M17 M18 L19 L20 K19 J19 F19 F20 G17 G18'.split()
assign={**{b:f'RF_RX_DATA[{i}]' for i,b in enumerate(rx)},**{b:f'RF_TX_DATA[{i}]' for i,b in enumerate(tx)},'K17':'RF_DATA_CLK','H16':'RF_FB_CLK','L16':'RF_RX_FRAME','J18':'RF_TX_FRAME'}
assign.update(dict(zip('T11 T10 T12 U12 V12 W13 T14 T15 P14 R14 Y16 Y17 W14 Y14 T16 U17 V15'.split(),'RF_SPI_SCK RF_SPI_MOSI RF_SPI_MISO RF_SPI_CS_B RF_RESET_B RF_ENABLE RF_TXNRX RF_EN_AGC RF_SYNC_IN PPS_IN TRIGGER_IN TRIGGER_OUT PPS_OUT REF_SELECT RF_STATUS0 RF_STATUS1 LED_STATUS'.split())))
# Mux choices are proposals until PS7 validate_bd_design has actually run.
mio={1:'QSPI_CS_B',2:'QSPI_DQ[0]',3:'QSPI_DQ[1]',4:'QSPI_DQ[2]',5:'QSPI_DQ[3]',6:'QSPI_SCK',28:'USB_ULPI_D[4]',29:'USB_ULPI_DIR',30:'USB_ULPI_STP',31:'USB_ULPI_NXT',32:'USB_ULPI_D[0]',33:'USB_ULPI_D[1]',34:'USB_ULPI_D[2]',35:'USB_ULPI_D[3]',36:'USB_ULPI_CLK',37:'USB_ULPI_D[5]',38:'USB_ULPI_D[6]',39:'USB_ULPI_D[7]',40:'SD0_CLK',41:'SD0_CMD',42:'SD0_D[0]',43:'SD0_D[1]',44:'SD0_D[2]',45:'SD0_D[3]',48:'UART_TX',49:'UART_RX',52:'USB_PHY_RESET_B'}
for b,d in p20.items():
 n=d['name'];m=re.fullmatch(r'PS_MIO(\d+)_50[01]',n)
 if m and int(m[1]) in mio:assign[b]=mio[int(m[1])]
 if n.startswith('PS_DDR_'):
  dn=n.removesuffix('_502').replace('PS_DDR_','')
  mm=re.fullmatch(r'(DQ|DM|A|BA|DQS_P|DQS_N)(\d+)',dn)
  assign[b]='DDR_'+(f'{mm[1]}[{mm[2]}]' if mm else {'CKP':'CK_P','CKN':'CK_N','DRST_B':'RESET_B','VREF0':'VREF','VREF1':'VREF'}.get(dn,dn))
assign.update({'D8':'BOOT_VMODE0','D5':'BOOT_VMODE1'})
for b,n in {'E7':'PS_CLK','C7':'PS_POR_B','B10':'PS_SRST_B','F9':'JTAG_TCK','G6':'JTAG_TDI','F6':'JTAG_TDO','J6':'JTAG_TMS','R11':'FPGA_DONE','R10':'FPGA_INIT_B','L6':'FPGA_PROGRAM_B','U13':'GND'}.items():assign[b]=n
fields=['package_ball','official_pin_name','pin_function','io_bank','differential_pair','clock_capability','power_domain','required_io_standard','assigned_rpu_signal','source_reference','verification_status']
out=[]
for b in sorted(p20,key=lambda b:(ROWS.index(b[0]),int(b[1:]))):
 d=p20[b];n=d['name'];bank=d['bank'];pair=re.match(r'IO_L(\d+)[PN]_.*_(\d+)$',n)
 fun='PL_IO' if n.startswith('IO_') else 'DDR' if n.startswith('PS_DDR') else 'PS_REFERENCE' if n=='PS_MIO_VREF_501' else 'PS_MIO' if n.startswith('PS_MIO') else 'GROUND' if n.startswith('GND') else 'POWER' if n.startswith('VCC') else 'RESERVED' if n.startswith('RSVD') else 'DEDICATED'
 power=('VCCO_'+bank if fun=='PL_IO' else 'VCCO_DDR' if bank=='502' else 'VCCO_MIO'+('0' if bank=='500' else '1') if bank in ('500','501') else n if fun=='POWER' else 'VCCO_0' if bank=='0' else '')
 std='LVCMOS18' if b in assign and fun=='PL_IO' else 'SSTL135 (DDR3L proposal)' if fun=='DDR' else 'LVCMOS33 (proposal)' if fun=='PS_MIO' else 'N/A'
 out.append([b,n,fun,bank,f'L{pair[1]}_BANK{pair[2]}' if pair else '', 'MRCC' if 'MRCC' in n else 'SRCC' if 'SRCC' in n else 'PS_CLK' if n=='PS_CLK_500' else '',power,std,assign.get(b,''),'AMD xc7z020clg400pkg.txt 2012-09-18; UG865 v1.9 Table 1-5','VERIFIED_PACKAGE; PROPOSED_ALLOCATION' if b in assign else 'VERIFIED_PACKAGE'])
with (P/'hardware/pinout/xc7z020_clg400.csv').open('w') as f:
 w=csv.writer(f);w.writerow(fields);w.writerows(out)
with (P/'hardware/pinout/xc7z010_clg400.csv').open('w') as f:
 w=csv.writer(f);w.writerow(['package_ball','official_pin_name','bank','io_type']);w.writerows((b,d['name'],d['bank'],d['io']) for b,d in p10.items())
diff=[{'ball':b,'xc7z020':p20[b]['name'],'xc7z010':p10[b]['name'],'status':'NOT_IDENTICAL'} for b in p20 if p20[b]['name']!=p10[b]['name']]
(P/'docs/validation/task002/package-comparison.json').write_text(json.dumps({'positions_compared':400,'identical':400-len(diff),'differences':diff},indent=2)+'\n')
(P/'hardware/pinout/assignments.json').write_text(json.dumps(assign,indent=2)+'\n')
print(json.dumps({'pins':len(out),'differences':len(diff),'functions':dict(collections.Counter(r[2] for r in out)),'different_balls':diff},indent=2))
