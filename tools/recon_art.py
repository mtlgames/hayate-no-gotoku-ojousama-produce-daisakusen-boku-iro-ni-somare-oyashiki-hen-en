"""Decode retail graphics into labelled survey sheets under work/recon (read-only)."""
import re
import struct

import ndspy.color
import ndspy.model
from PIL import Image, ImageDraw

from check_rom import ROOT
from recon import retail

OUT = ROOT / "work/recon"
SIZES = ((8, 8), (16, 16), (32, 32), (64, 64),
         (16, 8), (32, 8), (32, 16), (64, 32),
         (8, 16), (8, 32), (16, 32), (32, 64))


def tiles(data):
    size, start = struct.unpack_from("<II", data, 40)
    pixels = data[24 + start:24 + start + size]
    if data[28] == 3:
        pixels = bytes(p for x in pixels for p in (x & 15, x >> 4))
    return [Image.frombytes("L", (8, 8), pixels[i:i+64]) for i in range(0, len(pixels), 64)]


def mapped(ts, nscr):
    w, h = struct.unpack_from("<HH", nscr, 24)
    img = Image.new("L", (w, h))
    for i, (u,) in enumerate(struct.iter_unpack("<H", nscr[36:])):
        if u & 1023 >= len(ts):
            continue
        t = ts[u & 1023]
        if u & 1024:
            t = t.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        if u & 2048:
            t = t.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        img.paste(t, (i * 8 % w, i * 8 // w * 8))
    return img


def grid(ts, width):
    img = Image.new("L", (width*8, ((len(ts)+width-1)//width)*8))
    for i, t in enumerate(ts):
        img.paste(t, (i % width * 8, i // width * 8))
    return img


def cells(ts, ncer, unit, linear=False):
    count, ext, off, mapping = struct.unpack_from("<HHII", ncer, 24)
    stride = 16 if ext else 8
    base = 24 + off + count * stride
    seen = set()
    for i in range(count):
        n, _, pos = struct.unpack_from("<HHI", ncer, 24 + off + i * stride)
        objects = []
        for j in range(n):
            a, b, c = struct.unpack_from("<HHH", ncer, base + pos + j*6)
            w, h = SIZES[(a >> 14)*4 + (b >> 14)]
            x, y = ((b+256) % 512)-256, ((a+128) % 256)-128
            start = ((c & 1023) << mapping) // unit
            objects.append((x, y, w, h, start, 0 if a & 256 else (b >> 12) & 3))
        if not objects or tuple(objects) in seen:
            continue
        seen.add(tuple(objects))
        left, top = min(o[0] for o in objects), min(o[1] for o in objects)
        canvas = Image.new("L", (max(o[0]+o[2] for o in objects)-left,
                                 max(o[1]+o[3] for o in objects)-top))
        for x, y, w, h, start, flip in reversed(objects):
            sub = ts[start:start+w*h//64]
            if not sub:
                continue
            if linear:
                pixels = b"".join(t.tobytes() for t in sub)
                img = Image.frombytes("L", (w, h), pixels.ljust(w*h, b"\0"))
            else:
                img = grid(sub, w//8)
            if flip & 1:
                img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            if flip & 2:
                img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            canvas.paste(img, (x-left, y-top), img.point(lambda p: 255 if p else 0))
        yield canvas


def pack(images, width=288):
    x = y = bottom = 0
    layout = []
    for img in images:
        if x and x+img.width > width:
            x, y = 0, bottom+3
        layout.append((img, (x, y)))
        bottom = max(bottom, y+img.height)
        x += img.width+3
    canvas = Image.new("RGB", (max(x+im.width for im, (x, _) in layout), bottom), "#383439")
    for img, pos in layout:
        canvas.paste(img, pos)
    return canvas


def graphics(files):
    for name, data in files.items():
        if not name.endswith(".NCGR"):
            continue
        key = name[:-5]
        stem = key.split("/")[1]
        ts = tiles(data)
        pal = files.get(key+".NCLR") or files.get(key[:-2]+".NCLR")
        def color(img):
            if pal and data[28] == 4 and len(pal) >= 552:
                colors = [((c >> shift) & 31)*8 for c, in struct.iter_unpack("<H", pal[40:552])
                          for shift in (0, 5, 10)]
                img.putpalette(colors)
                return img.convert("RGB")
            return img.point(lambda p: (p * (17 if data[28] == 3 else 1)) % 256)
        cell = files.get("Cell/"+stem+".NCER")
        if cell:
            imgs = [color(t).transpose(Image.Transpose.ROTATE_90) for t in cells(ts, cell, data[28]-2)]
            if imgs:
                yield key, pack(imgs)
                continue
        nscr = files.get(key+".NSCR")
        if nscr:
            img = mapped(ts, nscr)
        else:
            cols = struct.unpack_from("<H", data, 26)[0]
            img = grid(ts, 32 if cols == 65535 else cols)
        yield key, color(img).transpose(Image.Transpose.ROTATE_90)


def linear_banks(files):
    for name, data in files.items():
        if not name.endswith(".NCBR"):
            continue
        key = name[:-5]
        ts = tiles(data)
        if "_obj_" in name:
            banks = [key[3:]]
            if key == "Bg/map1_obj_m":
                banks.append("old_map1_obj_m")
            for stem in banks:
                parts = cells(ts, files["Cell/"+stem+".NCER"], 1, linear=True)
                yield stem, pack([img.point(lambda p: p*17).transpose(Image.Transpose.ROTATE_90)
                                  for img in parts])
        else:
            rows, cols = struct.unpack_from("<HH", data, 24)
            img = Image.frombytes("L", (cols*8, rows*8), b"".join(t.tobytes() for t in ts))
            if data[28] == 3:
                img = img.point(lambda p: p*17)
            yield key, img.transpose(Image.Transpose.ROTATE_90)


def alternate_maps(files):
    """Candidate shared tile banks. A filename match still needs an in-game check."""
    aliases = {
        "adv_m": "adv_bg_m", "adv_s": "adv_bg_s", "config_s": "config_bg_s",
        "network_s": "network_bg_s", "setup_s": "setup_bg_s", "today_s": "today_bg",
        "contest_exp_bg_m2": "contest_exp_bg_m", "contest_res_bg_s2": "contest_res_bg_s1",
        "contest_res_bg_s3": "contest_res_bg_s1", "network_dataget_bg_s4": "network_dataget_bg_s",
        "network_datamanagement_bg_s5": "network_datamanagement_bg_s2",
        "network_datamanagement_bg_s6": "network_datamanagement_bg_s4",
        "shop_bg_s2": "shop_bg_s1", "shop_bg_s3": "shop_bg_s1", "shop_win_s": "shop_win",
        "konami_logo": "KONAMI_logo", "end_bg3a2_l": "end_bg3a_l", "end_bg3b_l": "end_bg3b2_l",
        "end_bg3d2_r": "end_bg3d_r", "end_bg3e_l": "end_bg3e2_l",
    }
    for key, nscr in files.items():
        if not key.endswith(".NSCR") or key[:-4]+"NCGR" in files:
            continue
        name = key[3:-5]
        bank = aliases.get(name, name[:-1])
        if name.startswith("myroom_s"):
            bank = "myroom_bg_s"+name[-1]
        elif name.startswith("contest_vs_bg"):
            bank = "contest_vs_bg2"
        elif name.startswith(("end_bg1_", "end_bg2_")):
            bank = name[:-2]
        elif name.startswith(("contest_main_bg_s", "network_fight_bg_s")):
            bank = name[:-3]+"chara"+name[-2:]
        data = files.get("Bg/"+bank+".NCGR")
        if data:
            img = mapped(tiles(data), nscr)
            yield name+" / "+bank, img.point(lambda p: p*17 if data[28] == 3 else p).transpose(
                Image.Transpose.ROTATE_90)


def textures(files):
    ndspy.color.prepareLUTs()
    seen = set()
    for name, data in files.items():
        if not data.startswith(b"BMD0") or b"TEX0" not in data:
            continue
        model = ndspy.model.NSBMD(data)
        for _, palette in model.palettes:
            palette.colors = [ndspy.color.pack(*c) if isinstance(c, tuple) else c for c in palette.colors]
        for (key, tex), (_, pal) in zip(model.textures, model.palettes, strict=True):
            if bytes(tex.data1) in seen:
                continue
            seen.add(bytes(tex.data1))
            try:
                img = tex.renderAsImage(pal)
            except IndexError:
                img = tex.renderAsImage(max((p for _, p in model.palettes), key=lambda p: len(p.colors)))
            img.thumbnail((160, 160))
            yield name[:-6]+"/"+key, img


def sheets(prefix, entries):
    index = []
    page = 0
    y = x = 1600
    for name, img in entries:
        for top in range(0, img.height, 600):
            part = img.crop((0, top, img.width, min(img.height, top+600)))
            if y + part.height + 20 > 1520:
                x, y = x+332, 0
                if x >= 1328:
                    if page:
                        canvas.save(OUT / f"{prefix}{page:02}.png")
                    page += 1
                    x = 0
                    canvas = Image.new("RGB", (1328, 1520), "#333337")
                    draw = ImageDraw.Draw(canvas)
            part.thumbnail((328, 600))
            draw.text((x, y), name, fill="yellow")
            canvas.paste(part, (x, y+15))
            index.append(f"{prefix}{page:02} {x} {y} {name}")
            y += part.height+20
    canvas.save(OUT / f"{prefix}{page:02}.png")
    (OUT / (prefix+".txt")).write_text("\n".join(index)+"\n", encoding="utf8")
    print(prefix, page, "pages", len(index), "panels")


if __name__ == "__main__":
    _, rom = retail()
    assets = {rom.filenames.filenameOf(i): bytes(b) for i, b in enumerate(rom.files)}
    OUT.mkdir(parents=True, exist_ok=True)
    sheets("art", graphics(assets))
    sheets("map", alternate_maps(assets))
    sheets("linear", linear_banks(assets))
    sheets("tex", textures(assets))
