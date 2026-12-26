"""Контроль общих выводов U1 для двух вариантов CLG400 по свежему XML KiCad."""
import argparse
import re
import xml.etree.ElementTree as ET
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "docs/references"


def check(ok, reason):
    if not ok:
        raise SystemExit(reason)


def pinout(part):
    rows = (REF / f"xc7z{part}clg400pkg.web.txt").read_text().splitlines()
    pins = {}
    for row in rows:
        fields = row.split()
        if not fields or not re.fullmatch(r"[A-HJ-NPRT-Y](?:[1-9]|1[0-9]|20)", fields[0]):
            continue
        ball, name = fields[:2]
        check(ball not in pins, f"Дубликат {ball} в карте {part}")
        pins[ball] = name
    check(len(pins) == 400, f"Неполная карта {part}")
    return pins


def validate(xml):
    main, alt = pinout("020"), pinout("010")
    nets = {}
    for net in ET.parse(xml).findall("./nets/net"):
        for node in net.findall("node[@ref='U1']"):
            ball = node.attrib["pin"]
            check(ball not in nets, f"Повторный вывод U1.{ball}")
            nets[ball] = net
    check(nets.keys() == main.keys() == alt.keys(), "Набор шаров U1 не совпадает с AMD")
    unused = {34: 0, 35: 0}
    excluded = 0
    for ball, name in main.items():
        net = nets[ball]
        label = net.attrib["name"]
        free = label.startswith("unconnected-(") and len(net.findall("node")) == 1
        if name != alt[ball]:
            check(alt[ball] == "NC" and name.startswith("IO_") and name.endswith("_13"),
                  f"Неожиданное расхождение AMD на {ball}")
            check(free, f"U1.{ball} недоступен у XC7Z010, обнаружена цепь {label}")
            excluded += 1
        elif name == "VCCO_13":
            check(label == "+1V8_PL_IO", f"Проверить питание VCCO_13 на {ball} ({label})")
        elif name.startswith("IO_") and free:
            unused[int(name.split("_")[-1])] += 1
    check(excluded == 25, "Изменился набор исключённых шаров")
    print(f"25 выводов NC не задействованы. Без цепей в банках 34/35: {unused}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--netlist", required=True, type=Path)
    validate(parser.parse_args().netlist)
