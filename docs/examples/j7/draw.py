"""Generate the RPU-D1 J7 study with gost-drafting and kicad-tool. No fabrication output."""
import csv
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

OUT = Path(__file__).resolve().parent
PROJECT = OUT.parents[2]
HW = PROJECT / "hardware"
BOARD = HW / "RPU-1.kicad_pcb"
HOME = Path.home()
CODE = "ДЕМО.758754.001"  # Illustration only, no registration in the product numbering system.
os.environ.setdefault("ESKD_FONT", str(HOME / ".local/share/fonts/gosttypeb.ttf"))
os.environ.setdefault("MPLBACKEND", "Agg")
sys.path.insert(0, str(HOME / ".codex/skills/gost-drafting/scripts"))
import eskd as E
import kicad_pcb
import normcheck

TOOL = HOME / ".local/bin/kicad-tool"


def source():
    """Reject changes to the view orientation, footprint or schematic before reusing this layout."""
    board = kicad_pcb.load_board(BOARD)
    part, = [c for c in board["comps"] if c["ref"] == "J7"]
    fp = json.loads(subprocess.check_output(
        [TOOL, "pcb", "query", "footprint", BOARD, "J7", "--format", "json"], cwd=HW))
    assert fp["layer"] == "F.Cu" and fp["rotation"] == 180
    assert fp["value"] == part["value"] == "BM08B-SRSS-TB"
    assert board["origin"] == (94, 156) and set(board["outline"]) == {(0,0),(0,76),(108,76),(108,0)}
    ox, oy = board["origin"]
    centre = fp["at"]["x"] - ox, oy - fp["at"]["y"]
    assert centre == (9, 51.5)
    # Retain KiCad's actual rounded-corner ratios, which the CLI summary omits.
    K = kicad_pcb.K
    tree = K._parse(K._tok(BOARD.read_text()))
    item, = [f for f in kicad_pcb._all(tree, "footprint") if f[1] == fp["lib_id"]
             and ["Reference", "J7"] in [v[1:3] for v in kicad_pcb._all(f, "property")]]
    nets = {n[1]: n[2] for n in kicad_pcb._all(tree, "net")}
    pads = []
    for p, native in zip(fp["pads"], kicad_pcb._all(item, "pad"), strict=True):
        name = p["number"]
        assert name == native[1] and p["shape"] == "roundrect"
        x = round(p["absolute"]["x"] - fp["at"]["x"], 6)
        y = round(fp["at"]["y"] - p["absolute"]["y"], 6)
        w, h = p["size"]["x"], p["size"]["y"]
        radius = min(w, h) * float(K._get(native, "roundrect_rratio")[1])
        if name == "MP":
            assert (abs(x), y, w, h, round(radius, 5)) == (4.8, -1.2, 1.2, 1.8, 0.25)
        else:
            assert (x, y, w, h, round(radius, 5)) == (4.5-int(name), 1.325, 0.6, 1.55, 0.15)
        net = nets[K._get(native, "net")[1]]
        pads.append((name, x, y, w, h, radius, net))
    assert sorted(p[0] for p in pads) == list("12345678") + ["MP", "MP"]
    assert sorted(p[1] for p in pads if p[0] == "MP") == [-4.8, 4.8]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        path = Path(tmp) / "J7.net"
        subprocess.run([TOOL, "sch", "netlist", HW / "RPU-1.kicad_sch", "-o", path],
                       cwd=HW, check=True)
        signals = {}
        for line in path.read_text().splitlines():
            if match := re.search(r'\(net \(code "[^"]+"\) \(name "([^"]+)"', line):
                current = match[1]
            if pin := re.search(r'\(node \(ref "J7"\) \(pin "([^"]+)"', line):
                signals[pin[1]] = current
    assert signals == {p[0]:p[-1] for p in pads}
    assert all(signals[str(n)] == "GND" for n in (2,4,6,8))
    assert signals["MP"].startswith("unconnected-")
    with (PROJECT / "docs/validation/sync15/matrix.csv").open() as f:
        matrix = {row["J7"]:row for row in csv.DictReader(f)}
    rows = []
    for i in "12345678":
        direction = "-"
        if i in matrix:
            assert matrix[i]["net_3V3"] == signals[i]
            direction = {"input":"IN", "output":"OUT"}[matrix[i]["direction_U1"]]
        rows.append([i, signals[i].split("/")[-1], direction])
    return board, part, pads, centre, rows


def land(sh, x, y, w, h, r):
    """Copper edges and centre marks in paper coordinates."""
    l, b, u, t = x-w/2, y-h/2, x+w/2, y+h/2
    with sh.group("geom"):
        for z in (b, t):
            sh.line((l+r,z), (u-r,z))
        for z in (l, u):
            sh.line((z,b+r), (z,t-r))
        for a, cx, cy in [(0,u-r,t-r),(90,l+r,t-r),(180,l+r,b+r),(270,u-r,b+r)]:
            sh.arc((cx,cy), r, a, a+90)
        sh.center((x,b-2),(x,t+2), short=True)


def draw():
    board, part, pads, centre, rows = source()
    assert E.FONT_FILE and not normcheck.check_code(CODE)
    sh = E.Sheet("A3", "RPU-D1\nJ7 land pattern", CODE, scale="1:1")
    t = sh.text
    t(150, 278, "J7 - JST " + part["value"], size=E.S70)
    E.view_label(sh, 150, 265, "А", "20:1")
    # Detail A is oriented exactly as in the board view, including the pin 1 notch.
    X, Y, k = 150, 183, 20
    def detail(pt):
        return X + (pt[0]-centre[0])*k, Y + (pt[1]-centre[1])*k
    for p, q in part["body"]["outer"] + part["body"]["inner"]:
        sh.line(detail(p), detail(q), E.LW_THIN, ls=E.LS_HIDDEN, track=False)
    for name, dx, dy, w, h, radius, net in pads:
        x, y = X + k*dx, Y + k*dy
        land(sh, x, y, w*k, h*k, radius*k)
        if name != "MP":
            t(x, 181, name, size=E.S50)
        else:
            t(x + (7 if dx < 0 else -7), 132, name, size=E.S35)
    sh.center((70,209.5),(230,209.5))
    sh.center((39,159),(261,159))
    sh.dim((80,225),(100,225),12,"1")
    sh.dim((80,225),(220,225),25,"7х1=7")
    sh.dim((220,225),(246,179),12,"1,3")
    sh.dim((54,139),(246,139),-21,"9,6")
    sh.dim((42,146),(258,146),-41,"10,8")
    sh.dim((260,159),(228,209.5),12,"2,525","v")
    sh.dim((74,194),(74,225),-42,"1,55","v")
    sh.dim((47,141),(47,177),-15,"1,8","v")
    # Locator, based on the actual front-side component outlines.
    bx, by = 292, 190
    t(346, 278, "RPU-D1 / FRONT VIEW", size=E.S50)
    def loc(p):
        return bx+p[0], by+p[1]
    with sh.group("geom"):
        sh.poly([loc(pt) for pt in board["outline"][:-1]])
        for component in board["comps"]:
            if component["side"] != "top" or component["dnp"]:
                continue
            for p,q in component["body"]["outer"]:
                sh.line(loc(p),loc(q),0.15,c="0.47",track=False)
        for _, dx, dy, w, h, *_ in pads:
            x, y = loc((centre[0]+dx,centre[1]+dy))
            sh.line((x,y-h/2),(x,y+h/2),w,track=False)
    E.detail_circle(sh, loc(centre), 7, "А", (286,254))
    sh.dim((bx,by),(bx+108,by),-11,"108*")
    sh.dim((bx+108,by),(bx+108,by+76),10,"76*","v")
    t(346, 165, "J7 / SYNCHRONIZATION", size=E.S50)
    sh.table(292,157,["PIN","NET","I/O"],rows+[["MP","NC","-"]],
             [20,68,20],h=8,hh=9,size=E.S35)
    t(125, 88, "COPPER LANDS", size=E.S50)
    sh.table(35,80,["PIN","COUNT","WIDTH","LENGTH","CORNER R"],
             [["1–8","8","0,6","1,55","0,15"],["MP","2","1,2","1,8","0,25"]],
             [30,26,38,38,48], h=10,size=E.S35)
    t(35, 38, "1. * REFERENCE DIMENSIONS. ALL DIMENSIONS IN MILLIMETRES.",ha="left")
    t(35, 28, "2. DASHED LINES SHOW THE CONNECTOR BODY AND CONTACTS.",ha="left")
    t(35, 18, "3. MP = MOUNTING LANDS. NO ELECTRICAL CONNECTION.",ha="left")
    t(322, 68, "EXAMPLE ONLY - NOT FOR FABRICATION",size=E.S50)
    assert sum(1 for r in sh.rec if r[0]=="T" and r[3]==CODE) == 2
    print("Geometry:", sh.check())
    print("Text:", normcheck.lint_sheet(sh))
    sh.save(pdf=OUT/(CODE+".pdf"), png=OUT/(CODE+".png"), dpi=160)


if __name__ == "__main__":
    draw()
