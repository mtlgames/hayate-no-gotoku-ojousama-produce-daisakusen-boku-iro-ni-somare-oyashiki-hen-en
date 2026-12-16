"""Phase 5. Mark IKA fields and resident UI text without touching the translation."""
from bisect import bisect_left
from collections import Counter, defaultdict
import json
import re
import struct

from ndspy import _common

from check_rom import ROOT
from recon import records, word

OUT = ROOT / "work/marker"
ARENA = 0x0214F3E0

# Each repeated window gets its own proof. The narrowest variant sets the
# marker width for the shared field.
VARIANTS = {
    "item": ("item-buy", "inventory"),
    "item-detail": ("inventory-detail",),
    "dress": ("dress-buy", "equipped", "wardrobe", "status-dress"),
    "dress-detail": ("dress-buy-detail", "wardrobe-detail", "status-detail"),
    "appeal": ("appeal-title",),
    "appeal-detail": ("rental-detail",),
    "video": ("video-buy",),
    "chapter": ("chapter-buy",),
    "music": ("playing",),
}


def repack(name, original, payloads):
    """Move only parsed fields, and fix absolute label addresses at their new locations."""
    refs = []
    fields = list(records(name, original, Counter(), refs))
    stream = bytearray()
    offsets, deltas = [], [0]
    last = 0
    for (_, off, old), payload in zip(fields, payloads, strict=True):
        assert len(payload) <= 250 and b"\0" not in payload
        stream.extend(original[last:off])
        stream.extend(bytes((92, len(payload)+4)) + payload + b"\0\0")
        last = off + len(old) + 4
        offsets.append(off)
        deltas.append(len(stream)-last)
    stream.extend(original[last:])

    def moved(p):
        return p + deltas[bisect_left(offsets, p)]

    for pos in refs:
        struct.pack_into("<I", stream, moved(pos), moved(word(original, pos)))
    stream.extend(bytes(-len(stream) % 16))
    assert [b for _, _, b in records(name, stream, Counter())] == payloads
    return stream


def relocate(arm, pointers, patches, tail=None):
    """Append a third startup copy after ITCM and DTCM. Keep .bss and both old copies intact.
    tail: optional function(ram address) -> bytes appended after the strings (the VWF hook code)."""
    start, end = struct.unpack_from("<II", arm, 0xb9c)
    assert (start, end) == (0x212faa0, 0x212fab8) and word(arm, 0x9d20) == ARENA
    block = bytearray()
    code = bytearray(arm[:-24])
    for off, text in patches.items():
        dest = ARENA + len(block)
        for p in pointers[off]:
            assert word(code, p) == 0x2000000 + off
            struct.pack_into("<I", code, p, dest)
        block.extend(text + b"\0")
        block.extend(bytes(-len(block) % 4))
    if tail:
        block.extend(tail(ARENA + len(block)))
    block.extend(bytes(-len(block) % 32))
    struct.pack_into("<II", code, 0xb9c, start+len(block), end+len(block)+12)
    struct.pack_into("<I", code, 0x9d20, ARENA+len(block))
    return code + block + arm[-24:] + struct.pack("<III", ARENA, len(block), 0)


def arm_group(i, p):
    if i < 6:
        return "dialogue"
    if i < 23:
        return "map" if i not in (8, 10, 14, 17, 21) else "prompt"
    if i < 32:
        return "command"
    if i == 32:
        return "appeal-detail"
    if i in (33, 63):
        return "outfit"
    if i < 44:
        return "room"
    if i < 48:
        return "setup"
    if i < 50:
        return "item-detail"
    if i == 54:
        return "name"
    if i == 61 or i == 1808:
        return "date"
    if i == 64:
        return "dress-detail"
    if 65 <= i < 79:
        return "training"
    if 79 <= i < 84:
        return "title"
    if 84 <= i < 435:
        if p < 0xf2434:
            return "item" if (p-0xf1a44) % 16 == 0 else "item-detail"
        if p < 0xf2ee8:
            return "appeal" if (p-0xf2434) % 28 == 0 else "appeal-detail"
        return "video"
    if 440 <= i < 677:
        if p < 0xf3f50 or 0x116dc8 <= p < 0x116eb0:
            return "speaker"
        if p < 0x116dc8:
            return "dress"
        if p < 0x116ee0:
            return "speaker"
        return "dress-detail"
    if 684 <= i < 693:
        return "chapter"
    if 712 <= i < 1657:
        return "voice"
    if 1657 <= i < 1696:
        return "music"
    if 1696 <= i < 1740:
        return "cg"
    if 1740 <= i < 1778:
        return "contest"
    if i in (1789, 1790, 1791, 1792, 1793, 1817, 1818, 1819):
        return "network"
    if 1803 <= i < 1808:
        return "data"
    if 1794 <= i < 1817:
        return "wireless"
    if i in (708, 709, 1849, 1850, 1851):
        return "error"
    if i in (705, 1831, 1832, 1833):
        return "saving"
    return "prompt"


def entries(path):
    return json.loads(path.read_text(encoding="utf8"))["entries"]


def apply(rom):
    OUT.mkdir(exist_ok=True, parents=True)
    limits = {}
    for line in (ROOT/"docs/boxes.tsv").read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            group, _, width, *_ = line.split("\t")
            limits[group] = int(width)
    rows = []

    def mark(e, group, number, lines=1):
        token = f"[{number:03X}]"
        width = (limits["appeal-title"] if group == "appeal" else
                 min(limits[g] for g in (group, *VARIANTS.get(group, ()))))
        sample = (token+" The quick brown fox jumps over the lazy dog")[:width-1]+"!"
        assert len(sample) == width and sample.startswith(token)
        text = "\n".join([sample]*lines)
        if group == "video" and lines == 2:
            text = sample + "\n" + (sample[:width-limits["chapter"]-1]+"!" if number == 264 else "")
        jp = e["jp"].replace("@n", "\n").replace("{br}", "\n")
        if group == "date":
            jp = re.sub(r"%0?2d", "99", jp)
        rows.append((e["id"], group, jp, text))
        return text

    ptrs = defaultdict(list)
    for p, (v,) in enumerate(struct.iter_unpack("<I", rom.arm9)):
        ptrs[v-0x2000000].append(4*p)
    patches = {}
    skipped = []
    for i, e in enumerate(entries(ROOT/"script/arm9.json")):
        if i in (53, 435, 436, 437, 438) or re.fullmatch("(%[ds])+", e["jp"]):
            skipped.append(e["id"])
            continue
        off = e["off"]
        group = arm_group(i, ptrs[off][0])
        text = mark(e, group, i, e["jp"].count("{br}")+1)
        patches[off] = text.encode("ascii")
    rom.arm9 = relocate(rom.arm9, ptrs, patches)
    n = 0x1000
    for path in sorted((ROOT/"script/ika").glob("*.json")):
        data = []
        for e in entries(path):
            group = e["role"]
            if e["id"] == "sys_map_02b#0001":
                group = "narration"
            text = mark(e, group, n, 2 if group == "choice" else e["jp"].count("@n")+1)
            n += 1
            data.append(text.replace("\n", "" if group == "choice" else "@n").encode("ascii"))
        file = "scra/"+path.stem+".bin"
        rom.setFileByName(file, repack(path.stem, rom.getFileByName(file), data))
    title = mark(entries(ROOT/"script/banner.json")[0], "banner", 0xfff, 3)
    banner = bytearray(rom.iconBanner)
    banner[0x240:] = title.encode("utf-16le").ljust(256, b"\0")*6
    struct.pack_into("<H", banner, 2, _common.crc16(banner[32:0x840]))
    rom.iconBanner = banner
    assert len(rows) + len(skipped) == 32346
    with (OUT/"text.tsv").open("w", encoding="utf8") as out:
        print("#id\tgroup\tjp\ten", file=out)
        for key, group, jp, text in rows:
            for i, label in enumerate((group, *VARIANTS.get(group, ())), 1):
                shown = text
                if label == "appeal":
                    split = limits[label]
                    shown = text[:split] + "\n" + text[split:]
                print(key if i == 1 else f"{key}#{i}", label, jp.replace("\n", r"\n"),
                      shown.replace("\n", r"\n"), sep="\t", file=out)
    print(f"{len(rows)} markers, kept functional {skipped}")
