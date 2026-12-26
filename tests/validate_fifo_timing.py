"""Разрешены только изменения прямых участков FIFO. Все переходы фиксированы."""
from pathlib import Path
import gzip
import tempfile
from collections import defaultdict

import pcbnew as k
from validate_common_io import check
from validate_root import PROJECT, get, load
from validate_fifo import BUS, preserve_fifo, review, uid

DATA = PROJECT / 'docs/validation/fifo-timing'


def contacts(board):
    vias = defaultdict(list)
    for t in board.GetTracks():
        if isinstance(t, k.PCB_VIA):
            vias[t.GetNetname()].append(t)
    return {(z.GetZoneName(), uid(t)) for z in board.Zones() if not z.GetIsRuleArea()
            for t in vias[z.GetNetname()] if z.HitTestFilledArea(z.GetFirstLayer(), t.GetPosition())}


def fixed(root):
    for obj in root:
        if isinstance(obj, list):
            if obj[0] == 'segment':
                continue
            if obj[0] == 'zone':
                obj = [item for item in obj if not (isinstance(item, list) and item[0] == 'filled_polygon')]
        yield obj


def segments(root):
    items = get(root, 'segment')
    index = {get(t, 'uuid')[0][1]: t for t in items}
    check(len(index) == len(items), 'Повтор UUID участка')
    return index


def preserve_timing(native, board, out):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'before.kicad_pcb'
        path.write_bytes(gzip.decompress((DATA / 'before.kicad_pcb.gz').read_bytes()))
        old, before = load(path), k.LoadBoard(str(path))
        # Выполняем исходные проверки с прежними числом участков и порогами DFM.
        ft, ft_pcb = preserve_fifo(old, before, Path(tmp))

    check(list(fixed(old)) == list(fixed(native)), 'Изменено что-то кроме дорожек и заливки')
    check(contacts(before) == contacts(board), 'Изменились контакты переходов с заливками')
    nets = {n[1]: n[2] for n in get(old, 'net')}
    a, b = segments(old), segments(native)
    check(len(a) == 5502, 'Исходная ревизия FIFO')
    check(all(a[i] == b[i] for i in a.keys() & b.keys()), 'Изменён сохранённый UUID')
    def names(src, other):
        return {nets[get(src[i], 'net')[0][1]] for i in src.keys() - other.keys()}
    changed = names(a, b)
    check(changed == names(b, a) and changed <= BUS - {'FIFO_CLK'}, 'Посторонние изменения')
    # Вновь применяем пределы исходного этапа ко всей шине на текущей плате.
    review(board, {uid(t) for t in ft_pcb.GetTracks()}, out)
    print(f'PASS — изменены {len(changed)} цепи FIFO. Удалено {len(a.keys()-b.keys())}, '
          f'добавлено {len(b.keys()-a.keys())} участков. CLK, все переходы и контакты заливок сохранены.')
    return ft, ft_pcb
