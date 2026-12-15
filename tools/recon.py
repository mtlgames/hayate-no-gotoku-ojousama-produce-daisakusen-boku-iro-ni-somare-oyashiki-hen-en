"""Inspect HuneX IKA 3.1 records and ARM9 string candidates in the supported dump."""
import re
import struct
from collections import Counter

import ndspy.rom

from check_rom import ROOT, check


def rom_path():
    path = next(line.split(None, 1)[1] for line in (ROOT/"rom.sha1").read_text().splitlines()
                if line and not line.startswith("#"))
    return ROOT/path


def retail():
    check()
    raw = rom_path().read_bytes()
    return raw, ndspy.rom.NintendoDSRom(raw)


def word(data, pos):
    return struct.unpack_from("<I", data, pos)[0]


def pointer(data, pos):
    dest = word(data, pos)
    assert dest < len(data) and data[dest] == 35, (hex(pos), hex(dest))
    return dest


def field(data, pos):
    end = pos + data[pos+1]
    assert data[pos] == 92 and pos+4 <= end <= len(data) and data[end-2:end] == b"\0\0"
    return end, data[pos+2:end-2]


def messages(data, pointers=None):
    """The count in STAY_DAMAGE is one short. Follow the actual end of each group."""
    start = pointer(data, 0x44)
    targets = []
    for pos in range(0x40, start, 8):
        assert data[pos:pos+4] == b"&\x0c$\x01"
        targets.append(pointer(data, pos+4))
        if pointers is not None:
            pointers.append(pos+4)
    assert len(targets) == 87
    for label, limit in zip(targets, targets[1:]+[len(data)]):
        pos = label + 2 + data[label+1]
        declared = int.from_bytes(data[pos:pos+2], "little")
        pos += 2
        actual = 0
        while pos < limit and data[pos] == 92:
            offset = pos
            pos, payload = field(data, pos)
            yield "contest", offset, payload
            actual += 1
        assert pos <= limit and not any(data[pos:limit])
        assert actual == declared + (data[label+2:label+14] == b"STAY_DAMAGE\0")


def records(name, data, refs, pointers=None):
    """Yield kind, length-tag offset, raw text. Validate known label operands as we go."""
    assert data[:32] == b"IKA SEQ SYSTEM  v3.1 HuneX 2007 "
    count = data[47]
    pos = 32 + 16*count
    assert word(data, 32) == pos
    for p in range(32, pos, 16):
        assert data[p+4:p+15] == b"FILETOPADDR" and data[p+15] == count
        pointer(data, p)
        if pointers is not None:
            pointers.append(p)
    if name == "cpu_param":
        assert data[50:63] == b"CPU_PARAM_TBL"
        return
    if name == "cont_mesage":
        yield from messages(data, pointers)
        return

    labels, targets = set(), set()
    while pos < len(data):
        if data[pos] == 0:
            pos += 1
            continue
        if data[pos] == 35:
            labels.add(pos)
            pos += 2 + data[pos+1]
            continue
        assert data[pos] == 38 and data[pos+2] == 36, (name, hex(pos))
        op, argc = data[pos+1], data[pos+3]
        pos += 4
        for j in range(argc):
            if ((op in (0x0a, 0x0c, 0x14) and j == 0) or
                    (op in (0x0d, 0x16, 0x98) and j == argc-1)):
                targets.add(pointer(data, pos))
                if pointers is not None:
                    pointers.append(pos)
                refs[op] += 1
                pos += 4
            elif op in (0x3c, 0x3e, 0x9a) and j == argc-1:
                offset = pos
                pos, payload = field(data, pos)
                yield {0x3c: "dialogue", 0x3e: "speaker", 0x9a: "choice"}[op], offset, payload
            elif data[pos] == 37 and data[pos+1] in b"LG/PD" and data[pos:pos+2] == data[pos+3:pos+5]:
                pos += 5
            else:
                pos += 2
    assert pos == len(data) and targets <= labels, (name, targets-labels)


def arm_candidates(arm):
    """Conservative starting list. Inline arrays and non-kanji symbols need separate review."""
    targets = {p[0]-0x02000000 for p in struct.iter_unpack("<I", arm)}
    for offset in sorted(targets):
        if not 0xf0d04 <= offset < 0x12bdc0:
            continue
        payload = arm[offset:arm.index(0, offset)]
        if not re.fullmatch(rb"(?:[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc]|[ -~\n])+", payload):
            continue
        if re.search("[ぁ-んァ-ヶ一-龠]", payload.decode("cp932", "replace")):
            yield offset, payload


def inventory(rom):
    counts, refs, controls = Counter(), Counter(), Counter()
    chars = set()
    for i, data in enumerate(rom.files):
        path = rom.filenames.filenameOf(i)
        if not path.startswith("scra/"):
            continue
        counts["files"] += 1
        for kind, pos, payload in records(path[5:-4], bytes(data), refs):
            text = payload.decode("cp932")
            assert text.encode("cp932") == payload, (path, pos)
            counts[kind] += 1
            controls.update(re.findall("@.", text))
            chars.update(text)
    for offset, payload in arm_candidates(bytes(rom.arm9)):
        counts["arm"] += 1
        chars.update(payload.decode("cp932"))
    return counts, refs, controls, chars


if __name__ == "__main__":
    _, rom = retail()
    counts, refs, controls, chars = inventory(rom)
    print(counts, {hex(k): n for k, n in sorted(refs.items())})
    print(controls, len(chars), "characters")
