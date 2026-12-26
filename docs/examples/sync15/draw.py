"""Rebuild the sheet 15 documentation from the working RPU-D1 project (no hardware writes).

Run with ~/.local/share/codex-gost/venv/bin/python docs/examples/sync15/draw.py
Requires KiCad CLI, the installed gost-drafting toolkit and the local GOST type B font.
"""
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from collections import defaultdict
import xml.etree.ElementTree as ET

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parents[2]
HW = PROJECT / "hardware"
os.environ.setdefault("ESKD_FONT", str(Path.home() / ".local/share/fonts/gosttypeb.ttf"))
os.environ.setdefault("MPLBACKEND", "Agg")
sys.path.insert(0, str(Path.home() / ".codex/skills/gost-drafting/scripts"))
import eskd as E
import normcheck as N
import textdocs as T
import ugo as U
import ezdxf

# Provisional engineering identifiers, not registered product codes.
BASE = "ДЕМО.468153.015"
E3, PE3 = BASE + "Э3", BASE + "ПЭ3"
ALIASES = {"U48":"DD48", "U49":"DD49", "U50":"VD50", "J7":"XP7"}
V18, V33 = "+1V8_PL_IO", "+3V3_CONFIG"
POWER = {V18:"+1,8 В", V33:"+3,3 В"}
VALUES = {"1k 1%":"1 кОм", "10k 1%":"10 кОм", "47k 1%":"47 кОм",
          "330R 1%":"330 Ом", "33R 1%":"33 Ом", "100nF":"100 нФ"}
W = U.LW


def source():
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        xml = Path(work)/"net.xml"
        subprocess.run(["kicad-cli","sch","export","netlist","--format","kicadxml",
                        "-o",xml,"RPU-1.kicad_sch"],cwd=HW,check=True)
        subprocess.run([sys.executable,"tests/validate_sync.py","--netlist",xml],
                       cwd=PROJECT,check=True)
        tree = ET.parse(xml)
    with (HW/"bom/sync15.csv").open(encoding="utf-8-sig") as f:
        bom = {r["reference"]:r for r in csv.DictReader(f)}
    pins = {}
    for net in tree.findall("nets/net"):
        for node in net.findall("node"):
            ref, pin = node.get("ref"), node.get("pin")
            if ref in bom or (ref=="U1" and pin in ("R14","Y16","W14","Y17")):
                pins[f"{ref}.{pin}"] = net.get("name")
    return bom, pins


class Circuit:
    """Compare the electrical graph of the drawn wires against a fresh KiCad netlist."""
    def __init__(self, sh, source_pins):
        self.sh = sh
        self.source = source_pins
        self.pins = {}
        self.edges = []
        self.labels = {}
        self.refs = set()

    def pin(self, name, xy):
        assert name not in self.pins, name
        self.pins[name] = tuple(round(float(c),4) for c in xy)

    def wire(self, *points):
        for a,b in zip(points,points[1:]):
            assert (a[0]==b[0]) != (a[1]==b[1]), (a,b)
            self.edges.append((a,b))
        U.wire(self.sh, points)

    def dot(self, pt):
        U.junction(self.sh, pt)

    def ground(self, pt):
        self.labels[pt] = "GND"
        x,y = pt
        with self.sh.group("ugo"):
            self.sh.line(pt,(x,y-3),W)
            self.sh.line((x-3,y-3),(x+3,y-3),0.7)
            self.sh.box(x-3,y-3.4,x+3,y-2.6,"общий провод")

    def power(self, pt, net):
        self.labels[pt] = net
        U.power_label(self.sh,pt,POWER[net])

    def ref(self, name):
        assert name not in self.refs
        self.refs.add(name)
        return ALIASES.get(name,name)

    def verify(self):
        assert self.pins.keys()==self.source.keys(), self.pins.keys() ^ self.source.keys()
        graph = defaultdict(set)
        points = {p for p in self.pins.values() if isinstance(p,tuple)} | set(self.labels) | set(self.sh.junctions)
        points.update(xy for edge in self.edges for xy in edge)
        # Crossings without a node are not points on either wire.
        for (x,y),(u,v) in self.edges:
            for a,b in points:
                if min(x,u)<=a<=max(x,u) and min(y,v)<=b<=max(y,v):
                    graph[x,y].add((a,b))
                    graph[a,b].add((x,y))
        for pt,label in self.labels.items():
            graph[pt].add(label)
            graph[label].add(pt)
        for pin,pt in self.pins.items():
            seen, todo = set(), [pt]
            while todo:
                p=todo.pop()
                if p not in seen:
                    seen.add(p)
                    todo.extend(graph[p]-seen)
            net = self.source[pin]
            expected = {p for p,n in self.source.items() if n==net}
            actual = {p for p,loc in self.pins.items() if loc in seen}
            assert actual == expected, (pin,net,expected ^ actual)
            assert seen & set(self.labels.values()) == ({net} & set(self.labels.values()))
        print("Matched",len(self.pins)-4,"local pins including NC and four FPGA endpoints.")


def logic(c, name, model, base, left, right):
    """A two-channel device with separate power and control fields."""
    sh = c.sh
    ref = c.ref(name)
    x0,x1 = 223,275
    upper,lower = base+11,base-51
    with sh.group("ugo"):
        sh.box(x0,lower,x1,upper,ref)
        sh.rect(x0,lower,x1-x0,upper-lower,W,track=False)
        for x in (x0+14,x1-14):
            sh.line((x,lower),(x,upper),W,track=False)
        for y in (base-10,base-30):
            sh.line((x0,y),(x1,y),W,track=False)
        for side,items in [(-1,left),(1,right)]:
            x = x0 if side==-1 else x1
            for number,label,delta in items:
                y=base-delta
                end = (x+8*side,y)
                sh.line((x,y),end,W)
                sh.text(x+4*side,y+3,str(number),size=E.S25)
                sh.text(x-7*side,y,label,size=E.S25)
                c.pin(f"{name}.{number}",end)
        sh.text(249,upper+5,ref,size=E.S50)
        sh.text(249,lower-5,model,size=E.S35)
        for y in (base,base-40):
            if name=="U48":
                sh.text(249,y+4.5,"1",size=E.S35)
                # Positive-going Schmitt buffer, two distinct thresholds.
                sh.poly([(243,y-5),(250.5,y-5),(250.5,y),(255,y)],W,closed=False,track=False)
                sh.poly([(247.5,y-5),(247.5,y),(250.5,y)],W,closed=False,track=False)
            else:
                sh.text(249,y+4,"RTX",size=E.S35)
                for yy,sgn in ((y-1.5,1),(y-5,-1)):
                    sh.line((243,yy),(255,yy),W,track=False)
                    x=249+6*sgn
                    sh.poly([(x-2*sgn,yy+1),(x,yy),(x-2*sgn,yy-1)],W,
                            closed=False,track=False)
        if name=="U49":
            sh.text(242,base-20,"B",size=E.S35)
            sh.text(256,base-20,"A",size=E.S35)
            sh.line((245,base-20),(253,base-20),W,track=False)
            sh.arrow((245,base-20),(-1,0),L=2.4,Wd=1.3)


def connector(c, model):
    sh=c.sh
    ref=c.ref("J7")
    sh.text(56,271,ref,size=E.S50)
    names=["Вход PPS","Общий","Вход запуска","Общий",
           "Выход PPS","Общий","Выход запуска","Общий"]
    order=[1,2,5,6,3,4,7,8]
    sh.table(30,265,["Цепь","Конт."],list(zip(names,order)),[40,12],h=20,hh=9,size=E.S35)
    sh.text(56,90,model,size=E.S35)
    for i,number in enumerate(order):
        y=246-20*i
        c.pin(f"J7.{number}",(82,y))
        if number%2==0:
            c.wire((82,y),(89,y))
            c.ground((89,y))
    # The unconnected mounting tabs are specified in note 3, not drawn as a signal pin.
    assert c.source["J7.MP"].startswith("unconnected-")
    c.pins["J7.MP"] = "MP"


def protection(c, model, taps):
    """TI SLVSBO7O, Fig. 6-2. Four steering pairs and one shared avalanche clamp."""
    sh=c.sh
    ref=c.ref("U50")
    sh.text(171,86,ref,size=E.S50)
    sh.text(169,18,model,size=E.S35)
    with sh.group("ugo"):
        sh.rect(91,28,92,52,W,track=False)
        sh.box(91,28,183,80,ref)
        def line(a,b):
            sh.line(a,b,W,track=False)
        def dot(p):
            sh.dot(p,0.6)
        def diode(x,y,clamp=False):
            line((x,y-2.2),(x,y+2.2))
            sh.poly([(x-2.5,y-2.2),(x+2.5,y-2.2),(x,y+2.2)],W,track=False)
            line((x-2.5,y+2.2),(x+2.5,y+2.2))
            if clamp:
                line((x-2.5,y+2.2),(x-2.5,y+1))
        for y in (37,71):
            line((105,y),(171,y))
        for x,num in taps:
            z=x+7
            c.pin(f"U50.{num}",(x,80))
            sh.text(x+2.7,83.8,str(num),size=E.S25)
            line((x,80),(x,54))
            line((x,54),(z,54))
            dot((z,54))
            for y in (37,71):
                if z!=105: dot((z,y))
            for y in (45.5,62.5):
                line((z,y-8.5),(z,y-2.2))
                diode(z,y)
                line((z,y+2.2),(z,y+8.5))
        line((171,37),(171,51.8))
        diode(171,54,True)
        line((171,56.2),(171,71))
        for x,num in [(113,3),(145,8)]:
            line((x,37),(x,28))
            dot((x,37))
            sh.text(x+2.7,25,str(num),size=E.S25)
            c.pin(f"U50.{num}",(x,28))
        for num,y in zip((6,7,9,10),(70,59,48,37)):
            line((183,y),(191,y))
            sh.text(187,y+3,str(num),size=E.S25)
            line((189.8,y+1.2),(192.2,y-1.2))
            line((189.8,y-1.2),(192.2,y+1.2))
            c.pin(f"U50.{num}",(191,y))
    c.wire((113,28),(113,20),(145,20),(145,28))
    c.dot((129,20))
    c.wire((129,20),(129,15))
    c.ground((129,15))


def passive(c,bom,ref,start,angle):
    func = U.capacitor if ref.startswith("C") else U.resistor
    ends=func(c.sh,start,angle,c.ref(ref),VALUES[bom[ref]["value"]])
    for n,pt in ends.items():
        c.pin(ref+"."+n,pt)


def channels(c,bom):
    sh=c.sh
    logic(c,"U48",bom["U48"]["candidate"],246,[(1,"1A",0),(2,"Общ.",20),(3,"2A",40)],
          [(6,"1Y",0),(5,"VCC",20),(4,"2Y",40)])
    logic(c,"U49",bom["U49"]["candidate"],166,[(7,"B1",0),(8,"VCCB",15),(4,"Общ.",25),(6,"B2",40)],
          [(2,"A1",0),(1,"VCCA",15),(5,"DIR",25),(3,"A2",40)])
    # Supply and direction control. DIR is tied to VCCA (A to B).
    for y in (226,141):
        c.wire((215,y),(209,y),(209,y-3))
        c.ground((209,y-3))
    c.wire((283,226),(289,226),(289,229))
    c.power((289,229),V18)
    c.wire((215,151),(209,151),(209,153))
    c.power((209,153),V33)
    c.wire((283,141),(289,141),(289,153))
    c.wire((283,151),(289,151))
    c.dot((289,151))
    c.power((289,153),V18)
    # J7 contact, U50 channel, pull-down, series, FPGA-side resistor, FPGA ball.
    routes=[(1,1,600,602,604,"R14"),(5,4,601,603,605,"Y16"),
            (3,2,610,608,606,"W14"),(7,5,611,609,607,"Y17")]
    taps=[]
    table=[]
    for i,(contact,esd,pull,series,pl,ball) in enumerate(routes):
        transmit = i>=2
        y=246-40*i
        x=98+16*i
        c.wire((82,y),(185,y))
        c.dot((x,y))
        c.wire((x,y),(x,80))
        taps.append((x,esd))
        c.dot((164,y))
        passive(c,bom,f"R{pull}",(164,y),-90)
        c.ground((164,y-20))
        passive(c,bom,f"R{series}",(205 if transmit else 185,y),180 if transmit else 0)
        c.wire((205,y),(215,y))
        if transmit:
            c.wire((283,y),(375,y))
            c.dot((310,y))
            passive(c,bom,f"R{pl}",(310,y),-90)
            c.ground((310,y-20))
        else:
            c.wire((283,y),(300,y))
            passive(c,bom,f"R{pl}",(300,y),0)
            c.wire((320,y),(375,y))
        c.pin("U1."+ball,(375,y))
        with sh.group("ugo"):
            sh.line((375,y),(379,y),W)
            sh.circle((380,y),1,W,track=False)
            sh.box(379,y-1,381,y+1,"вывод ПЛИС")
        sh.text(350,y+4.5,c.source["U1."+ball],size=E.S35)
        sh.text(385,y,"U1:"+ball,ha="left")
        for a in (155,330):
            sh.arrow((a,y),(-1 if transmit else 1,0),L=3,Wd=1.6)
        table.append([c.source[f"J7.{contact}"].split("/")[-1],contact,esd])
    protection(c,bom["U50"]["candidate"],taps)
    sh.table(28,74,["Цепь","XP7","VD50"],table,[34,10,12],h=10,hh=9,size=E.S25)
    sh.text(56,80,"Цепи защиты",size=E.S35)


def bypass(c,bom):
    sh=c.sh
    for i,(x,name,pin) in enumerate([(212,"C910","DD48:5"),(248,"C911","DD49:1"),(284,"C912","DD49:8")]):
        passive(c,bom,name,(x,88),-90)
        c.power((x,88),V33 if i==2 else V18)
        c.ground((x,76.5))
        sh.text(x+6,72,pin,ha="left",size=E.S25)


def schema(bom, source_pins):
    sh=E.Sheet("A3","Узел синхронизации RPU-D1\nСхема электрическая\nпринципиальная",E3,scale="")
    c=Circuit(sh,source_pins)
    connector(c,bom["J7"]["candidate"])
    channels(c,bom)
    bypass(c,bom)
    sh.text(144,276,"Внешние цепи",size=E.S50)
    sh.text(355,276,"ПЛИС U1, лист 03",size=E.S50)
    sh.text(249,282,"Синхронизация",size=E.S50)
    sh.text(249,273,"RPU-D1, лист 15",size=E.S35)
    for i,note in enumerate(["1. +1,8 В — цепь +1V8_PL_IO.",
                              "2. +3,3 В — цепь +3V3_CONFIG.",
                              "3. Лапки MP вилки XP7 и выводы",
                              "6, 7, 9, 10 сборки VD50 свободны."]):
        sh.text(321+(4 if i==3 else 0),92-7*i,note,ha="left",size=E.S35)
    c.verify()
    assert c.refs==set(bom)
    return sh


def parts(bom):
    pe=T.PE("Узел синхронизации RPU-D1",PE3,heads=True,min_group=2)
    for ref,part in bom.items():
        value = part["value"]
        mpn = part["candidate"]
        if ref.startswith("R"):
            name=f"Чип-резистор 0402, {VALUES[value]} ±1 %\n{mpn} Panasonic"
            note = {600:"Входы XP7",602:"Входы DD48",604:"Выходы DD48",
                    606:"Входы DD49",608:"Выходы DD49",610:"Выходы XP7"}[int(ref[1:])//2*2]
        elif ref.startswith("C"):
            name=f"Керамический, 0402, {VALUES[value]}, X7R\n{mpn} TDK"
            note="Цепи питания\nDD48, DD49"
        elif ref=="J7":
            name=f"Вилка {mpn} JST, шаг 1 мм"
            note="В проекте J7"
        else:
            name = {"U48":"Буфер с входами Шмитта", "U49":"Преобразователь уровней",
                    "U50":"Сборка защитных диодов"}[ref]
            name += "\n" + mpn + " Texas Instruments"
            note = f"В проекте {ref}"
        pe.add(ALIASES.get(ref,ref),name,note)
    pe.build()
    return pe


def check(sh, code):
    assert not N.check_code(code)
    assert sum(1 for r in sh.rec if r[0]=="T" and r[3]==code) == (2 if code==E3 else 1)
    bad=sh.check()+N.lint_sheet(sh)
    if bad:
        raise ValueError(bad)


def export():
    if not E.FONT_FILE or not __debug__:
        raise RuntimeError("Run without -O and with GOST font installed")
    bom,netlist=source()
    sh=schema(bom,netlist)
    check(sh,E3)
    pe=parts(bom)
    refs={it[3] for it in sh.rec if it[0]=="T"}
    positions={ALIASES.get(r,r) for r in bom}
    assert not N.check_refs(positions & refs, [it["ref"] for it in pe.items])
    assert sum(int(it['cells'][2]) for it in pe.rows if it['kind']=='item') == len(positions) == 19
    assert len(pe._pages())==1, len(pe.rows)
    page=E.Sheet("A4",pe.title,PE3,form="2",doc="text")
    pe._draw_page(page,pe.rows,True)
    check(page,PE3)
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        d=Path(work)
        sh.to_dxf(d/(E3+".dxf"))
        doc=ezdxf.readfile(d/(E3+".dxf"))
        # Keep the schematic strokes at 0.35 mm in model space as well as on paper.
        doc.layers.get("ESKD_TEXT").color=7
        # The local GOST font lacks U+2014 in CAD viewers without font fallback.
        for txt in doc.modelspace().query("TEXT"):
            txt.dxf.text=txt.dxf.text.replace("—","-")
        doc.layers.add("E3_CIRCUIT",color=7,lineweight=35)
        for ent,rec in zip(doc.modelspace(),sh.rec,strict=True):
            if rec[0] in ("L","C") and rec[3]==W:
                assert ent.dxftype() in ("LINE","CIRCLE")
                ent.dxf.layer="E3_CIRCUIT"
        doc.saveas(d/(E3+".dxf"))
        doc=ezdxf.readfile(d/(E3+".dxf"))
        assert not doc.audit().has_errors
        assert positions <= {it.dxf.text for it in doc.modelspace().query("TEXT")}
        sh.save(pdf=d/(E3+".pdf"),png=d/(E3+".png"),dpi=180)
        page.save(pdf=d/(PE3+".pdf"),png=d/(PE3+".png"),dpi=180)
        for f in d.iterdir():
            f.replace(OUT/f.name)
    print("Checked sheet geometry, numbering, DXF and 19 schematic / parts-list references.")


if __name__=="__main__":
    export()
