"""Estimate PD demand, preserving the original Task002 current assumptions."""
import csv
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with (root/'docs/architecture/power-budget.csv').open() as source:
    rows = list(csv.DictReader(source))
modes = list(rows[0])[2:]
assert len(rows) == 12 and len(modes) == 7
# Additional current allocations in A, not guaranteed maximum ratings.
hub12 = [.10, .05, .75, .75, .75, .75, .85]
hub33 = [.04, .03, .11, .11, .11, .11, .13]
fifo33 = [.09, .09, .22, .22, .22, .22, .25]
# Keep the old combined I/O envelope as reserve. Card and flash are now explicit.
sd_card = [.2, .005, .1, .1, .2, .2, .3]
qspi = [.025, .001, .005, .005, .005, .005, .025]
out = root/'docs/validation/power/budget.csv'
with out.open('w') as stream:
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow('mode U25_A U26_A U28_A U29_A U30_A U31_A U32_A U33_source_A U34_A U35_A U37_A U38_A U39_A U23_A U24_A input_W input_15V_A margin_30W margin_13.36V_2A_W'.split())
    for i, key in enumerate(modes):
        ps, pl, ram, aux, ddr, io, plio, rf, rfio, ref, phy, vtt = (
            float(rows[j][key]) for j in [0,1,2,3,4,5,6,7,8,10,9,11])
        # Split MIO/config 75/25 and USB3320 equivalent current 50/25/25
        # across AUX, MIO and VBAT. CONFIG retains the VTT bias. U4 VCCIO moved to USB on sheet 14.
        aux += ref + phy*.5
        mio = io*.75 + phy*.25 + sd_card[i] + qspi[i]
        config = io*.25 + .01
        plio += rfio + .02
        # Sheet 09. Reserve U45 + Y6, divider, pull-up and U47 on CONFIG.
        # U46 and the active REF_SELECT pull-down use PL_IO. Keep the AUX reserve.
        config += .010
        plio += .003
        # Лист 15. Две подтяжки 1 кОм, приёмник и преобразователь, короткий жгут.
        plio += .005
        config += .001
        # Лист 14. Подтяжки и D4 на CONFIG, U52 и UART на MIO, V15 на PL_IO.
        config += .012
        mio += .003
        plio += .003
        # DS187 Tables 5/6. Conservative per-bank allowance during startup,
        # including bank 13 for both assemblies. External loads stay additive.
        if key == 'startup_A_assumed':
            config += max(0, .093 - io*.25)
            plio += max(0, 3*.093 - float(rows[6][key]))
        # Sheet 05: 24 shunts, 1.45 V rail, -1% R, ideal half supply.
        if key == 'combined_peak_A_assumed':
            vtt = max(vtt, .45)
            assert vtt >= 24 * (1.45 / 2) / (40.2 * .99)
        # Делитель REFIN U33, два резистора 499 Ом ±0,01%, резерв при 1,45 В.
        ddr += vtt + .0015
        usb = hub33[i] + fifo33[i] + .10 + .06  # FT2232H, clocks/mux
        # Лист 14. Перенос 30 мА VCCIO U4, ещё 8 мА для U51/U52 и подтяжек.
        usb += .030 + .008
        # U38 supplies LO and PLL, U39 supplies the rest. No measured split yet.
        # Reserve the UG-673 TX feed separately, even if RF envelope includes it.
        tx_feed = .15 if key.startswith(('tx_', 'full_duplex_', 'max_dsp_', 'combined_peak_')) else 0
        lo, main_rf = rf/3, rf*2/3 + tx_feed
        pre = lo + main_rf + .01
        main = (ps+pl+ram+1.8*(aux+plio)+3.3*(mio+config)+1.35*ddr)/.87/5
        second = (1.2*hub12[i]+3.3*usb+1.8*pre)/.87/5 + phy*.25
        # 0.6 W envelope for PD, discharge, AON and power path overhead.
        power = (main+second)*5/.90 + .6
        values = [ps,pl+ram,aux,mio,config,plio,ddr,vtt,hub12[i],usb,pre,
                  lo,main_rf,main,second,power,power/15,30-power,26.72-power]
        writer.writerow([key.removesuffix('_A_assumed'),*[f'{x:.4f}' for x in values]])
