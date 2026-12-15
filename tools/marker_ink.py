"""Check marker ink in upright DS shots against the cartridge's Latin glyphs."""
import sys

from skill import SCRIPTS

sys.path.append(SCRIPTS)
from sheet import read_png, rotate  # noqa: E402


def alphabet(rom):
    font = rom.getFileByName("Font/LC_H.NFTR")
    glyphs = {}
    for i in range(95):
        p = 0x131dc + 3*i
        left, width, advance = font[p:p+3]
        assert advance == 5 and left+width <= advance
        p = 0x3c + 11*i
        bits = "".join(f"{v:08b}" for v in font[p:p+11])
        glyphs[chr(32+i)] = [("0"*left+bits[j:j+width]).ljust(5, "0").encode()
                             for j in range(0, 81, 9)]
    return glyphs


def ink(path, white=False):
    w, h, step, rows = rotate(read_png(path), 270)
    assert (w, h) == (384, 256)
    # Black, locked grey or red on a light background. Compare the entire cell,
    # including the bearings, so a clipped or overlapping run cannot match.
    table = {b"\0\0\0": 49, b"\xff\0\0": 49, b"\x7b"*3: 49, b"\xad"*3: 49}
    if white:
        table = {b"\xff"*3: 49}
    return [bytes(table.get(row[i:i+3], 48) for i in range(0, len(row), step)) for row in rows]


def locate(rows, glyphs, text):
    block = [b"".join(row) for row in zip(*(glyphs[c] for c in text))]
    for y, row in enumerate(rows[:-8]):
        x = row.find(block[0])
        while x >= 0:
            if all(rows[y+j].startswith(b, x) for j, b in enumerate(block)):
                yield x, y
            x = row.find(block[0], x+1)


def torture():
    data = "  " + "".join(map(chr, range(32, 127)))
    return "\n".join(data[i:i+25] for i in range(0, len(data), 25))


NAME = "Hinagiku Katsura"
STRESS = ("[Test]  Miss Hinagiku Katsura!", "123456789012345678901234567890", "End of page")


# Each entry identifies one actual marker on the named cold boot. Extra screens
# exercise shared fields in different windows. Numbers correspond to text.tsv.
PROOF = {
    "adv_00_02": "1000 1001", "adv_01_02": "18FD 18FE", "sys_map_02b": "85AA",
    "choice": "1562 1563 1564", "audience": "announcer", "winner": "announcer",
    "title_menu": "04F", "name": "036", "name_confirm": "037", "saving": "728",
    "save_error": "73B", "map": "013", "setup": "02E", "room_help": "02B",
    "training": "045 048 041", "strategy": "01D", "contest": "01C",
    "item_shop": "059 139", "item_buy": "071", "items": "071 1A5",
    "coordinate": "021 206", "dress_shop": "23D 299", "dress_buy": "250 299",
    "status": "206 27E", "appeal_list": "0F5 0F5-title 18D", "rental": "108 2AE",
    "outfit": "250 299", "rental_confirm": "108 2AD 18D", "voice": "35B", "music": "691 68B",
    "cg_list": "6A1", "network": "71B", "data_list": "70B",
    "data_receive": "708", "date": "03D", "banner": "FFF", "ascii": "ascii",
    "boot": "04F", "sys_08_06": "7F84 7F85", "stress": "name short",
}


def verify(rom, qa, text, boxes):
    glyphs = alphabet(rom)
    tests = {"ascii": torture().splitlines(), "name": [NAME], "short": STRESS}
    groups = {}
    contest = []
    windows = {}
    for row in boxes.read_text(encoding="utf8").splitlines():
        if row and not row.startswith("#"):
            group, _, width, shot, lines, *_ = row.split("\t")
            windows[group] = (shot.split("/")[-2], int(width), int(lines))
    for row in text.read_text(encoding="utf8").splitlines():
        if row.startswith("#"):
            continue
        key, group, _, sample = row.split("\t")
        number = sample[1:sample.index("]")]
        if group == "appeal-title":
            number += "-title"
        if key.startswith("cont_mesage#"):
            contest.append(number)
        assert len(sample.split(r"\n")) <= windows[group][2], key
        assert number not in tests or sample.split(r"\n") == tests[number], key
        tests[number] = sample.split(r"\n")
        groups.setdefault(number, set()).add(group)
    failures = []
    seen = set()
    for scene, ids in PROOF.items():
        path = qa/scene/"final.png"
        if not path.exists():
            failures.append(f"{scene}: missing")
            continue
        pixels = ink(path, scene == "room_help")
        for number in ids.split():
            if number == "announcer":
                # Announcements are randomized. Identify the full ID at the
                # actual bubble origin, then check all its lines as usual.
                bubble = [row[61:91] for row in pixels[190:199]]
                number = next((n for n in contest if any(locate(bubble, glyphs, f"[{n}]"))), None)
                if not number:
                    failures.append(f"{scene}: no contest marker")
                    continue
            ys = []
            for line in tests[number]:
                hit = next(((x, y) for x, y in locate(pixels, glyphs, line)
                            if not ys or y > ys[-1]), None)
                if hit is None:
                    failures.append(f"{scene}: missing {line!r} after {ys}")
                    break
                ys.append(hit[1])
            else:
                for group in groups.get(number, ()):
                    target, width, _ = windows[group]
                    if scene == target and max(map(len, tests[number])) == width:
                        seen.add(group)
    for group in windows.keys()-seen:
        failures.append(f"{group}: no full-width pixel proof in {windows[group][0]}")
    if failures:
        raise ValueError("\n".join(failures))
    print(f"Verified full marker ink on {len(PROOF)} boots, including ASCII 20-7E")
