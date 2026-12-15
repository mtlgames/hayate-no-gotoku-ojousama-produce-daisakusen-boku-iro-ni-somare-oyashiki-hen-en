"""NSBMD / NSBTX TEX0 3D textures for the textures group (tools/gfx.py handles NCGR/NCER/NSCR only).

    python -X utf8 tools/gfx_textures.py list  [FILE ...]         every texture: size, format, palette
    python -X utf8 tools/gfx_textures.py extract FILE [FILE ...]  PNGs to work/gfx/textures/src/
    python -X utf8 tools/gfx_textures.py import                   dry run: gfx/out/textures/tex/*.png into the ROM files
    python -X utf8 tools/gfx_textures.py roundtrip [FILE ...]     decode -> encode must be byte-identical

FILE is a ROM name such as 1Body/b_039_00.nsbmd (default: every .nsbmd/.nsbtx in the ROM). A PNG is
`<dir>__<file>.<texture name>.png` (for example `1Body__b_039_00.name.png`), mode P with the texture's own palette, the
same size as the texture. The redrawn PNGs live in gfx/out/textures/tex/ on purpose: tools/gfx.py collects only
gfx/out/<group>/*.png, so these are not mistaken for tile views.

Formats: 2 (4 colours), 3 (16), 4 (256) as indexed PNGs; 1 (A3I5) and 6 (A5I3) as RGBA PNGs written back to the nearest
palette colour and alpha level; 7 (direct colour) as RGBA; 5 (4x4 compressed) is listed but not handled.

Build hook: `gfx_textures.apply(rom, log)` (same shape as gfx.apply) rewrites the redrawn textures into an ndspy rom;
call it right after gfx.apply in build.py's English build. `import_all(files)` returns {ROM name: new bytes}."""
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

OUT = ROOT / "gfx" / "out" / "textures" / "tex"
SRC = ROOT / "work" / "gfx" / "textures" / "src"
BPP = {1: 8, 2: 2, 3: 4, 4: 8, 5: 2, 6: 8, 7: 16}


class TexError(Exception):
    pass


def png_name(rom_name, tex):
    stem = rom_name.rsplit(".", 1)[0]
    return stem.replace("/", "__") + "." + tex + ".png"


def parse_dict(data, at):
    """A Nitro 3D dictionary: (names, unit data bytes per entry)."""
    count = data[at + 1]
    tree_size = struct.unpack_from("<H", data, at + 6)[0]    # the tree, counted from the dictionary start
    p = at + tree_size
    unit, block = struct.unpack_from("<HH", data, p)
    p += 4
    units = [data[p + i * unit:p + (i + 1) * unit] for i in range(count)]
    p += count * unit
    names = [bytes(data[p + i * 16:p + (i + 1) * 16]).split(b"\0")[0].decode("ascii", "replace") for i in range(count)]
    return names, units, p + count * 16


def find_tex0(data):
    if data[:4] not in (b"BMD0", b"BTX0"):
        raise TexError("not a BMD0/BTX0 file")
    n = struct.unpack_from("<H", data, 0x0E)[0]
    for o in struct.unpack_from("<%dI" % n, data, 0x10):
        if data[o:o + 4] == b"TEX0":
            return o
    return None


def parse(data):
    """dict(base, textures=[...], palettes=[...]) of a file's TEX0, or None."""
    t = find_tex0(data)
    if t is None:
        return None
    texsize = struct.unpack_from("<H", data, t + 0x0C)[0] << 3
    texinfo = struct.unpack_from("<H", data, t + 0x0E)[0]
    texdata = struct.unpack_from("<I", data, t + 0x14)[0]
    palsize = struct.unpack_from("<I", data, t + 0x30)[0] << 3
    palinfo = struct.unpack_from("<I", data, t + 0x34)[0]
    paldata = struct.unpack_from("<I", data, t + 0x38)[0]
    names, units, _ = parse_dict(data, t + texinfo)
    textures = []
    for name, u in zip(names, units):
        off, param = struct.unpack_from("<HH", u, 0)
        w, h = 8 << ((param >> 4) & 7), 8 << ((param >> 7) & 7)
        fmt = (param >> 10) & 7
        size = w * h * BPP[fmt] // 8
        textures.append(dict(name=name, off=off << 3, param=param, w=w, h=h, fmt=fmt, c0=(param >> 13) & 1, size=size))
    pnames, punits, _ = parse_dict(data, t + palinfo)
    pals = []
    for name, u in zip(pnames, punits):
        pals.append(dict(name=name, off=struct.unpack_from("<H", u, 0)[0] << 3))
    starts = sorted({p["off"] for p in pals}) + [palsize]
    for p in pals:
        p["size"] = min(s for s in starts if s > p["off"]) - p["off"] if p["off"] < palsize else 0
    for tex in textures:
        want = tex["name"] + "_pl"
        match = [p for p in pals if p["name"] == want]
        tex["pal"] = match[0] if match else (pals[textures.index(tex)] if textures.index(tex) < len(pals) else None)
    return dict(base=t, texdata=t + texdata, paldata=t + paldata, textures=textures, palettes=pals, texsize=texsize)


def read_palette(data, info, pal):
    raw = data[info["paldata"] + pal["off"]:info["paldata"] + pal["off"] + pal["size"]]
    cols = []
    for (v,) in struct.iter_unpack("<H", raw[:len(raw) // 2 * 2]):
        r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
        cols.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2)))
    return cols


def rgb555(c):
    return (c[0] >> 3) | ((c[1] >> 3) << 5) | ((c[2] >> 3) << 10)


def decode(data, info, tex):
    """PIL image of one texture."""
    raw = data[info["texdata"] + tex["off"]:info["texdata"] + tex["off"] + tex["size"]]
    w, h, fmt = tex["w"], tex["h"], tex["fmt"]
    if fmt in (2, 3, 4):
        if fmt == 4:
            px = list(raw)
        elif fmt == 3:
            px = [v for b in raw for v in (b & 15, b >> 4)]
        else:
            px = [v for b in raw for v in (b & 3, (b >> 2) & 3, (b >> 4) & 3, b >> 6)]
        img = Image.new("P", (w, h))
        img.putdata(px)
        cols = read_palette(data, info, tex["pal"]) if tex["pal"] else []
        flat = [c for rgb in cols for c in rgb]
        img.putpalette(flat + [0] * (768 - len(flat)))
        if tex["c0"]:
            img.info["transparency"] = 0
        return img
    if fmt in (1, 6):
        cols = read_palette(data, info, tex["pal"])
        bits = 5 if fmt == 1 else 3
        out = []
        for b in raw:
            idx = b & ((1 << bits) - 1)
            a = b >> bits
            amax = (1 << (8 - bits)) - 1
            out.append(cols[idx] + (a * 255 // amax,))
        img = Image.new("RGBA", (w, h))
        img.putdata(out)
        return img
    if fmt == 7:
        out = []
        for (v,) in struct.iter_unpack("<H", raw):
            r, g, b = v & 31, (v >> 5) & 31, (v >> 10) & 31
            out.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 255 if v & 0x8000 else 0))
        img = Image.new("RGBA", (w, h))
        img.putdata(out)
        return img
    raise TexError(f"{tex['name']}: texture format {fmt} is not handled")


def encode(data, info, tex, img):
    """Bytes for one texture from a PNG of the same size (same format and palette as the original)."""
    w, h, fmt = tex["w"], tex["h"], tex["fmt"]
    if img.size != (w, h):
        raise TexError(f"{tex['name']}: PNG is {img.size}, texture is {(w, h)}")
    if fmt in (2, 3, 4):
        if img.mode != "P":
            raise TexError(f"{tex['name']}: the PNG must be an indexed (mode P) image with the extracted palette")
        cols = read_palette(data, info, tex["pal"])
        px = list(img.tobytes())
        if px and max(px) >= len(cols):
            raise TexError(f"{tex['name']}: index {max(px)} is outside the {len(cols)}-colour palette")
        if fmt == 4:
            return bytes(px)
        if fmt == 3:
            return bytes(px[i] | (px[i + 1] << 4) for i in range(0, len(px), 2))
        return bytes(px[i] | (px[i + 1] << 2) | (px[i + 2] << 4) | (px[i + 3] << 6) for i in range(0, len(px), 4))
    img = img.convert("RGBA")
    if fmt in (1, 6):
        cols = read_palette(data, info, tex["pal"])
        bits = 5 if fmt == 1 else 3
        amax = (1 << (8 - bits)) - 1
        old = data[info["texdata"] + tex["off"]:info["texdata"] + tex["off"] + tex["size"]]
        was = decode(data, info, tex).tobytes()
        now = img.tobytes()
        out = bytearray()
        for k in range(w * h):
            px = now[4 * k:4 * k + 4]
            if px == was[4 * k:4 * k + 4]:
                out.append(old[k])            # untouched pixel: keep its original byte (palette index ties)
                continue
            r, g, b, a = px
            idx = min(range(len(cols)), key=lambda i: (cols[i][0] - r) ** 2 + (cols[i][1] - g) ** 2 + (cols[i][2] - b) ** 2)
            out.append(idx | (round(a * amax / 255) << bits))
        return bytes(out)
    if fmt == 7:
        out = bytearray()
        px = img.tobytes()
        for k in range(w * h):
            r, g, b, a = px[4 * k:4 * k + 4]
            out += struct.pack("<H", rgb555((r, g, b)) | (0x8000 if a >= 128 else 0))
        return bytes(out)
    raise TexError(f"{tex['name']}: texture format {fmt} is not handled")


def rom_names(files):
    return sorted(n for n in files if n.lower().endswith((".nsbmd", ".nsbtx")))


def extract(files, name, out_dir=SRC):
    data = files[name]
    info = parse(data)
    out = []
    if info is None:
        return out
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for tex in info["textures"]:
        if tex["fmt"] == 5:
            continue
        p = out_dir / png_name(name, tex["name"])
        decode(data, info, tex).save(p)
        out.append(p)
    return out


def import_one(data, name, pngs):
    """New file bytes with the textures in `pngs` ({texture name: Path}) written back."""
    info = parse(data)
    buf = bytearray(data)
    by_name = {t["name"]: t for t in info["textures"]}
    for tname, path in pngs.items():
        if tname not in by_name:
            raise TexError(f"{name}: no texture {tname!r}")
        tex = by_name[tname]
        img = Image.open(path)
        raw = encode(data, info, tex, img)
        if len(raw) != tex["size"]:
            raise TexError(f"{name}/{tname}: encoded {len(raw)} bytes, expected {tex['size']}")
        a = info["texdata"] + tex["off"]
        buf[a:a + tex["size"]] = raw
    return bytes(buf)


def collect(directory=OUT):
    """{ROM name: {texture: PNG path}} from `<dir>__<file>.<texture>.png` names; ROM names are matched later."""
    out = {}
    for p in sorted(Path(directory).glob("*.png")):
        stem, tex = p.name[:-4].rsplit(".", 1)
        out.setdefault(stem, {})[tex] = p
    return out


def import_all(files, log=print, directory=OUT):
    by_stem = {n.rsplit(".", 1)[0].replace("/", "__"): n for n in rom_names(files)}
    changes = {}
    for stem, pngs in collect(directory).items():
        if stem not in by_stem:
            raise TexError(f"{stem}: no such texture file in the ROM")
        name = by_stem[stem]
        new = import_one(files[name], name, pngs)
        if new != files[name]:
            changes[name] = new
        if log:
            log(f"gfx textures {name}: {len(pngs)} PNGs, {'changed' if name in changes else 'identical'}")
    return changes


def apply(rom, log=print):
    """build.py hook: write every redrawn texture in gfx/out/textures/tex/ into the ndspy rom."""
    files = gfx.rom_files(rom)
    changes = import_all(files, log=log)
    for name, data in changes.items():
        rom.files[rom.filenames.idOf(name)] = data
    return changes


def roundtrip(files, names, tmp):
    bad = []
    n = 0
    for name in names:
        data = files[name]
        info = parse(data)
        if info is None:
            continue
        pngs = {}
        for tex in info["textures"]:
            if tex["fmt"] == 5:
                continue
            p = Path(tmp) / png_name(name, tex["name"])
            decode(data, info, tex).save(p)
            pngs[tex["name"]] = p
            n += 1
        if pngs and import_one(data, name, pngs) != data:
            bad.append(name)
    return n, bad


# ------------------------------------------------------------------ the costume name badges (1Body/b_039_NN `name`)

BADGES = ("Nagi", "Maria", "Hinagiku", "Sakuya", "Isumi", "Saki", "Wataru", "Ayumu", "Izumi", "Yukiji", "Hermione")
BADGE_BOX = (3, 3, 58, 26)        # x, y, w, h of the white card inside the border (the 64x32 texture)
BADGE_FONT = "LilitaOne-Regular.ttf"


def draw_badge(img, text):
    """Clear the card, then letter `text` black with the soft edge of the original brush type (grey ramp indices)."""
    from PIL import ImageDraw, ImageFont
    pal = img.getpalette()
    grey = [(pal[3 * i], i) for i in range(21)]                  # the card's own grey ramp: index 0 darkest, 20 white
    x0, y0, w, h = BADGE_BOX
    for size in range(30, 8, -1):
        font = ImageFont.truetype(str(ROOT / "fonts" / BADGE_FONT), size * 4)
        box = font.getbbox(text)
        if (box[2] - box[0]) / 4 <= w - 4 and (box[3] - box[1]) / 4 <= h - 4:
            break
    cov = Image.new("L", (w * 4, h * 4), 0)
    d = ImageDraw.Draw(cov)
    d.text(((w * 4 - (box[2] - box[0])) // 2 - box[0], (h * 4 - (box[3] - box[1])) // 2 - box[1]), text, font=font, fill=255)
    cov = cov.resize((w, h), Image.Resampling.BOX)
    px = img.load()
    for y in range(h):
        for x in range(w):
            c = cov.getpixel((x, y)) / 255
            v = 255 - c * (255 - grey[0][0])
            px[x0 + x, y0 + y] = min(grey, key=lambda g: abs(g[0] - v))[1]


def draw_all(files, out=OUT):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for n, text in enumerate(BADGES):
        name = f"1Body/b_039_{n:02d}.nsbmd"
        data = files[name]
        info = parse(data)
        tex = next(t for t in info["textures"] if t["name"] == "name")
        img = decode(data, info, tex)
        draw_badge(img, text)
        p = out / png_name(name, "name")
        img.save(p)
        made.append(p)
    return made


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    cmd, rest = args[0], args[1:]
    files = gfx.retail_files()
    names = rest or rom_names(files)
    if cmd == "list":
        for name in names:
            info = parse(files[name])
            if info is None:
                continue
            for t in info["textures"]:
                print(f"{name}\t{t['name']}\t{t['w']}x{t['h']}\tfmt{t['fmt']}\tc0={t['c0']}\tpal={t['pal'] and t['pal']['name']}")
    elif cmd == "extract":
        for name in names:
            for p in extract(files, name):
                print(p)
    elif cmd == "draw":
        for p in draw_all(files):
            print(p)
    elif cmd == "import":
        changes = import_all(files)
        print(f"{len(changes)} files change")
    elif cmd == "roundtrip":
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            n, bad = roundtrip(files, names, tmp)
        print(f"{n} textures round-tripped, {len(bad)} files differ")
        for b in bad:
            print("DIFF", b)
        return 1 if bad else 0
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
