"""Move-title cards (Bg/vtr_NNN) for the moves group:
    python -X utf8 tools/gfx.py render moves && python -X utf8 tools/gfx_moves.py [ids]
(`render` only clears gfx/out/moves/ because gfx/moves.tsv has no live rows; this script then writes every PNG.)

Each card is a cell family: c00 is the small reading caption, c01..cNN are the progressive reveal of the title, every
frame a subset of the final cell's OBJs. The OBJs only cover the retail glyph blocks, so the English title is laid out
inside that cover: Lilita One, dark fill with a white 2 px outline like the retail glyphs, one to three lines, the
largest size whose letters (each on its own small vertical offset, so a line can follow the zigzag of the blocks) all
sit inside the cover. The picture is drawn once on the final cell; every earlier frame is the same picture cut to that
frame's OBJs, so all frames agree with the final one and no new tiles are needed. Letters are nudged right (a few px)
so that fewer of them are cut by a reveal step.
The caption is the romanised reading in a 3x5 pixel font drawn here (the 8 px Silkscreen is too wide for the strip).

Reads work/gfx/src/vtr_NNN/ (python tools/gfx.py extract Bg/vtr_NNN, the retail views); writes gfx/out/moves/."""
import re
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402

SRC = ROOT / "work" / "gfx" / "src"
OUT = ROOT / "gfx" / "out" / "moves"
FONT = ROOT / "fonts" / "LilitaOne-Regular.ttf"
SS = 4
INF = 1e9

# id: (English, caption lines). A "|" in the English forces a line break; otherwise the splits are tried by the fit.
TITLES = {
    "002": ("So-So Campfire", ["BIMYOU NA FAIA KYANPU"]),
    "004": ("Heartbeat Till I Burn Out", ["MOETSUKIRU HODO NO", "HAATOBIITO!"]),
    "005": ("Let Me Give Orders", ["MEIREI SASERO"]),
    "007": ("Tianjin Burst Fist", ["CHUUKA TENSHIN", "SAKURETSUKEN"]),
    "009": ("Exorcism Charm of Promised Fate", ["YAKUSOKU SARETA", "UNMEI NO HAMAFUDA"]),
    "010": ("Peppy Blast!", ["GENKI IPPATSU!"]),
    "015": ("Dragon Upper", ["DORAGON APPAA"]),
    "016": ("Leonid Meteor Shower", ["SHISHIZA RYUUSEIGUN"]),
    "017": ("Afro, Launching!", ["AFURO DE IKIMAASU!"]),
    "018": ("Overlord: Instakill Ghost Wave", ["HAOU", "BYOUSATSU YUUREIHA"]),
    "021": ("Protect", ["KABAU"]),
    "022": ("Million-Volt Smile Carnival", ["EGAO 100MAN BORUTO NO", "KAANIBARU"]),
    "023": ("Miracle Shared Destiny", ["MIRAKURU", "UNMEI KYOUDOUTAI"]),
    "024": ("Chopin Douleur", ["SHOPAN DOURUURU"]),
    "027": ("Checkmate", ["CHEKKUMEITO"]),
    "028": ("A Page of Cool History?!", ["KUURU NA", "REKISHI GA 1 PEEJI!?"]),
    "029": ("One Truth Prevails... Maybe!", ["SHINJITSU WA", "ITSUMO 1TSU... KAMO!"]),
    "031": ("Drop: Rare Card", ["DOROPPU REA KAADO"]),
    "034": ("The Culprit's at Bonnou Temple", ["HOSHI WA BONNOUJI NI ARI"]),
    "035": ("Off-Kilter as a Human", ["HITO TOSHITE", "SHIN GA ZURETEIRU"]),
    "037": ("Blown Kissy", ["NAGE KICCHU"]),
    "038": ("Happy Mind", ["HAPPII MAINDO"]),
    "039": ("Punishment in Heaven's Name", ["TEN NI KAWARU", "OSHIOKI"]),
    "040": ("Spacing Out", ["BOO TTO SHITEIRU"]),
    "043": ("Lovely Flash!", ["RABURII FURASSHU!"]),
    "046": ("Prism Medallion", ["PURIZUMU MEDARION"]),
    "047": ("Secret Heart Contact", ["HIMITSU NO", "HAATO KONTAKUTO"]),
    "049": ("That's the Wrong Spell", ["JUMON GA", "CHIGAIMASU"]),
    "051": ("Holy Friends", ["HOORII FURENZU"]),
    "052": ("Mystery Metamorphose", ["MISUTERII", "METAMORUFOOZE"]),
    "055": ("Roar, My G-Pen!!", ["UNARE WATASHI NO", "G PEN!!"]),
    "056": ("Money Flash!!", ["MANEE FURASSHU!!"]),
    "057": ("Go, Tama!!", ["IKE! TAMA!!"]),
    "058": ("Cleaning Up Life!", ["JINSEI NO OSOUJI!"]),
    "059": ("Go, Muffy!!", ["IKINASAI MAFFII!"]),
    "060": ("Angel Smile", ["ENJERU SUMAIRU"]),
    "061": ("The President's Command!!", ["SEITOKAICHOU NO", "GOUREI!!"]),
    "062": ("Men! Do! Kote! Tsuki!!", ["MEN DOU KOTE", "TSUKI--!!"]),
    "063": ("Capable Sister", ["YUUNOU SHISUTAA"]),
    "064": ("Comeback Stream!!", ["TSUKKOMI SUTORIIMU"]),
    "065": ("Comedian Soul!", ["GEININ SOURU!"]),
    "066": ("Big Sis's Kindness", ["ANESAN NO YASASHISA"]),
    "067": ("Hand Soap!", ["HANDO SOOPU!"]),
    "068": ("Hachiyou Rokushiki: Gekiha Mekkyaku", ["HACHIYOU ROKUSHIKI", "GEKIHA MEKKYAKU"]),
    "069": ("Flight of the Cat!", ["NEKO NO HISHOU!"]),
    "070": ("Klutz Skill 200%", ["DOJIKKO SUKIRU", "200 PAASENTO"]),
    "071": ("Secret Art! Patchwork Dance!!", ["HIGI!", "PATCHIWAAKU NO MAI"]),
    "072": ("Glasses Beam!", ["MEGANE BIIMU!"]),
    "073": ("Japanese Anime Rules!!", ["NIHON NO ANIME WA", "SAIKOU DAA!!"]),
    "074": ("Feel It With Your Soul!!", ["TAMASHII DE", "KANJIRO!!"]),
    "075": ("Tsundere Is Cool!", ["TSUNDERE KAKKO", "II ZE!!"]),
    "076": ("Hamster Crash!!", ["HAMUSUTAA", "KURAASSHU!!"]),
    "077": ("What's Wrong with Normal?!!", ["FUTSUU DE NANI GA", "WARUINDAA!!"]),
    "078": ("The MTB Won't Stop!!", ["MAUNTEN BAIKU WA", "TOMARANAI!"]),
    "079": ("Carefree Smile~", ["TENSHIN RANMAN", "SUMAIRU~"]),
    "080": ("Class Rep Is the Strongest~", ["IINCHOUSAN WA", "SAIKYOU DA~"]),
    "081": ("Thanks, Bike Shorts!", ["SANKYUU SUPATSU!"]),
    "082": ("A Life of Booze, Money and Gambling!!", ["SAKE TO OKANE TO", "GYANBURU ICHIDAI!"]),
    "083": ("Beautiful Money!!", ["BYUUTIFURU", "MANEE!!"]),
    "084": ("Hopeless Sister", ["DAMEKKO SHISUTAA"]),
    "085": ("Tears? Who Needs Teeears!!", ["NAMIDA NANTE", "NAMIDA NANTEEEE!!"]),
    "086": ("Geppetto, You Jerk~~!!", ["ZEPETTO NO", "BAKAYAROU~~!!"]),
    "087": ("Magical|Hermione|Power~!", ["MAJIKARU", "HAAMAIONII PAWAA!"]),
}

# 3x5 pixel font for the captions (rows top to bottom, 1 = ink)
F35 = {
    "A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
    "E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
    "I": "111010010010111", "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
    "M": "101111111101101", "N": "110101101101101", "O": "010101101101010", "P": "110101110100100",
    "Q": "010101101111011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
    "U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
    "Y": "101101010010010", "Z": "111001010100111",
    "0": "111101101101111", "1": "010110010010111", "2": "110001010100111", "3": "110001010001110",
    "4": "101101111001001", "5": "111100110001110", "6": "011100111101111", "7": "111001010010010",
    "8": "111101111101111", "9": "111101111001110",
    "!": "010010010000010", "?": "110001010000010", ".": "000000000000010", "-": "000000111000000",
    ",": "000000000010100", "~": "000011110000000", ":": "000010000010000",
}


def parse(title):
    out = {}
    for line in open(SRC / title / "views.txt", encoding="utf8"):
        m = re.match(r"(\S+):(c\d+)\t(\d+)x(\d+) upright\tcell\torigin (-?\d+),(-?\d+)\t(.*)", line)
        if not m:
            continue
        objs = [tuple(int(v) for v in o.groups()[1:]) for o in
                re.finditer(r"\[(\d+)\] (-?\d+),(-?\d+),(\d+),(\d+) @(-?\d+),(-?\d+) pal(\d+) t(\d+)", m.group(7))]
        out[m.group(2)] = dict(size=(int(m.group(3)), int(m.group(4))), origin=(int(m.group(5)), int(m.group(6))),
                               rects=[(o[4], o[5], o[2], o[3]) for o in objs], pal=objs[0][6] if objs else 0)
    return out


def jp_line_count(v):
    """Lines in the retail card: frames c01.. grouped by the vertical position of the OBJs each one adds."""
    prev, lines, cur = set(), 0, []
    for c in sorted(v)[1:]:
        s = {tuple(r) for r in v[c]["rects"]}
        new = s - prev
        prev = s
        if not new:
            continue
        yc = (min(n[1] for n in new) + max(n[1] + n[3] for n in new)) / 2
        if not cur or yc - sum(cur) / len(cur) > 22:
            lines += 1
            cur = [yc]
        else:
            cur.append(yc)
    return lines


# the @ plane: x from -128, y from -8
PX, PY, PW, PH = -128, -8, 320, 170


def region(rects):
    m = np.zeros((PH, PW), bool)
    for x, y, w, h in rects:
        m[y - PY:y - PY + h, x - PX:x - PX + w] = True
    return m


def dilate(a, k):
    im = Image.fromarray((a * 255).astype(np.uint8))
    for _ in range(k):
        im = im.filter(ImageFilter.MaxFilter(3))
    return np.array(im) > 0


def integral(g):
    i = np.zeros((PH + 1, PW + 1), np.int32)
    i[1:, 1:] = g.astype(np.int32).cumsum(0).cumsum(1)
    return i


def covered(i, x, y, w, h):
    """Boolean array: rectangle (x, y, w, h) (plane indices, arrays broadcast) lies wholly inside the region."""
    x = np.asarray(x)
    y = np.asarray(y)
    inb = (x >= 0) & (y >= 0) & (x + w <= PW) & (y + h <= PH)
    xc = np.clip(x, 0, PW - w)
    yc = np.clip(y, 0, PH - h)
    s = i[yc + h, xc + w] - i[yc, xc + w] - i[yc + h, xc] + i[yc, xc]
    return inb & (s == w * h)


_fonts = {}


def letters(text, size, xs, track=1):
    """([(mask, bearing, top rel. baseline, advance)], cap height, descender depth) of a line at this size/condense."""
    key = (text, size, xs, track)
    if key in _fonts:
        return _fonts[key]
    font = ImageFont.truetype(str(FONT), size * SS)
    asc, _ = font.getmetrics()
    out = []
    pad = 8 * SS
    for ch in text:
        adv4 = font.getlength(ch)
        w4 = int(adv4) + 2 * pad
        h4 = asc * 2 + 2 * pad
        img = Image.new("L", (w4, h4), 0)
        ImageDraw.Draw(img).text((pad, pad), ch, font=font, fill=255)
        w = max(1, round(w4 * xs / SS))
        img = img.resize((w, h4 // SS), Image.Resampling.BOX).point(lambda v: 255 if v >= 112 else 0)
        a = np.array(img) > 0
        base = (pad + asc) / SS
        adv = adv4 * xs / SS + track
        if not a.any():
            out.append((None, 0, 0, adv))
            continue
        ys, xx = np.where(a)
        out.append((a[ys.min():ys.max() + 1, xx.min():xx.max() + 1], xx.min() - pad * xs / SS, ys.min() - base, adv))
    cap = font.getbbox("H")
    capp = round((cap[3] - cap[1]) / SS)
    desc = 0
    for m, bx, top, adv in out:
        if m is not None:
            desc = max(desc, round(top + m.shape[0]))
    _fonts[key] = (out, capp, desc)
    return _fonts[key]


def place(text, size, xs):
    """Ink x offsets (ints from the line's first ink pixel) of every letter, and the line's ink width."""
    lets, cap, desc = letters(text, size, xs)
    pen = 0.0
    xo = []
    for m, bx, top, adv in lets:
        xo.append(round(pen + bx))
        pen += adv
    ink = [i for i, l in enumerate(lets) if l[0] is not None]
    base = xo[ink[0]]
    return [x - base for x in xo], xo[ink[-1]] + lets[ink[-1]][0].shape[1] - base


def splits(words, n):
    if n == 1:
        yield [" ".join(words)]
        return
    for i in range(1, len(words) - n + 2):
        for rest in splits(words[i:], n - 1):
            yield [" ".join(words[:i])] + rest


def layout_candidates(en, jp_n):
    if "|" in en:
        yield en.split("|")
        return
    words = en.split(" ")
    for n in sorted({max(1, jp_n - 1), jp_n, 2 if jp_n == 1 else jp_n}):
        if n > len(words):
            continue
        ss = sorted(splits(words, n), key=lambda s: (max(len(x) for x in s), s))
        yield from ss[:3]


def stack(lines, size, xs):
    info, tops, y = [], [], 0
    for ln in lines:
        _, cap, desc = letters(ln, size, xs)
        tops.append(y)
        y += cap + max(3, desc + 1)
        info.append((cap, desc))
    return info, tops, tops[-1] + info[-1][0] + info[-1][1]


def dil(a, k):
    """Square dilation of a small bool array by k pixels (the same growth gfx.lettering draws its rings with)."""
    p = np.pad(a, k)
    out = np.zeros_like(p)
    for dy in range(-k, k + 1):
        for dx in range(-k, k + 1):
            out |= np.roll(np.roll(p, dy, 0), dx, 1)
    return out


TOL = 4   # ring pixels that may fall outside the cover per letter (the outermost ring is allowed to be cut)


DMAX = 6   # largest vertical step between neighbouring letters
STEP = {"009": 3, "064": 4, "081": 3, "082": 3}   # smaller where 6 px reads as a word break ("Com eback")
THIN = {"084"}   # 2 px outline only: with 3 px the letters are so small that "e" breaks up ("Sistur")
RINGS = (3, 2)


def solve_line(text, size, xs, base, U, gink, R, centre, E=16, minbase=None):
    """Place one line in the cover. Each letter gets a vertical offset e in [-E, E] around `base`, neighbours
    differing by at most 3, so the line may follow the cover's zigzag. The ink of every letter must lie in `gink`
    and its ring in U (at most TOL pixels cut). Returns (cost, x0, [e per ink letter]) with x0 the first ink pixel
    (@ coordinates), or None."""
    lets, cap, desc = letters(text, size, xs)
    offs, width = place(text, size, xs)
    ink = [i for i, l in enumerate(lets) if l[0] is not None]
    A_ink = np.fft.rfft2((~gink).astype(np.float32))
    A_ring = np.fft.rfft2((~U).astype(np.float32))
    xa = np.arange(XLO, XHI)
    nx = len(xa)
    es = np.arange(-E, E + 1)
    ne = len(es)
    pen_e = {d: 0.5 * d * d for d in range(-DMAX, DMAX + 1)}
    cost = None
    back = []
    for k, i in enumerate(ink):
        mask, bx, top, adv = lets[i]
        h, w = mask.shape
        kr = np.zeros((PH, PW), np.float32)
        ki = np.zeros((PH, PW), np.float32)
        ring = dil(mask, R)
        kr[:h + 2 * R, :w + 2 * R] = ring[:h + 2 * R, :w + 2 * R]
        ki[R:h + R, R:w + R] = mask
        out_ink = np.fft.irfft2(A_ink * np.conj(np.fft.rfft2(ki)), s=(PH, PW))
        out_ring = np.fft.irfft2(A_ring * np.conj(np.fft.rfft2(kr)), s=(PH, PW))
        xp = np.clip((xa - R - PX)[:, None], 0, PW - 1)
        yp = np.clip((base + es + round(top) - R - PY)[None, :], 0, PH - 1)
        ok = (out_ink[yp, xp] < 0.5) & (out_ring[yp, xp] < TOL + 0.5)
        if minbase is not None:
            ok &= (base + es >= minbase)[None, :]
        c = np.where(ok, 0.0, INF) + 0.05 * np.abs(es)[None, :]
        if k == 0:
            cost = c + (0.06 * np.abs(xa + width / 2 - centre))[:, None]
            continue
        # vertical step to the previous letter
        padded = np.full((nx, ne + 2 * DMAX), INF)
        padded[:, DMAX:DMAX + ne] = cost
        c1 = np.full(cost.shape, INF)
        arg_e = np.zeros(cost.shape, np.int8)
        for d in range(-DMAX, DMAX + 1):
            cand = padded[:, DMAX - d:DMAX - d + ne] + pen_e[d]
            better = cand < c1
            c1 = np.where(better, cand, c1)
            arg_e = np.where(better, d, arg_e)
        # horizontal gap to the previous letter: natural advance plus 0..GAPMAX extra px (or one px tighter)
        nat = offs[i] - offs[ink[k - 1]]
        new = np.full(cost.shape, INF)
        arg_x = np.zeros(cost.shape, np.int8)
        for dl, pdl in GAPS:
            s = nat + dl
            if s < 0 or s >= nx:
                continue
            shifted = np.full(cost.shape, INF)
            shifted[s:] = c1[:nx - s] + pdl
            better = shifted < new
            new = np.where(better, shifted, new)
            arg_x = np.where(better, dl, arg_x)
        cost = np.minimum(new + c, INF)
        back.append((arg_x, arg_e, nat))
    flat = int(cost.argmin())
    xi, e = divmod(flat, ne)
    if cost[xi, e] >= INF / 2:
        return None
    total = float(cost[xi, e])
    xk, ek = [int(xa[xi])], [e]
    for arg_x, arg_e, nat in reversed(back):
        dl = int(arg_x[xi, e])
        xi = xi - nat - dl
        e = e - int(arg_e[xi, e])
        xk.append(int(xa[xi]))
        ek.append(e)
    return total, xk[::-1], [int(es[q]) for q in ek[::-1]]


XLO, XHI = -125, 125
GAPS = ((-1, 2.0), (0, 0.0), (1, 0.8), (2, 2.0), (3, 4.0), (4, 7.0))
TIGHT = GAPS[:4]   # 3 px or more between two letters reads as a word space ("Medallio n")
KEEP_SIZE = 0.55  # a tight layout wins unless it shrinks the letters below this share of the loose one


def draw_line(plane, text, size, xs, xk, base, es, xshift=None):
    lets, cap, desc = letters(text, size, xs)
    k = 0
    for j, (mask, bx, top, adv) in enumerate(lets):
        if mask is None:
            continue
        x = xk[k] + (xshift[k] if xshift else 0) - PX
        y = base + es[k] + round(top) - PY
        plane[y:y + mask.shape[0], x:x + mask.shape[1]] |= mask
        k += 1


def try_layout(lines, size, xs, R, U, Ymin, Ymax, centre_x):
    info, tops, T = stack(lines, size, xs)
    if T > Ymax - Ymin + 6:
        return None
    top0 = Ymin + (Ymax - Ymin - T) // 2
    gink = U.copy()
    sols = []
    minbase = None
    for ln, (c, d), t in zip(lines, info, tops):
        base = top0 + t + c
        r = solve_line(ln, size, xs, base, U, gink, R, centre_x, minbase=minbase)
        if r is None:
            return None
        cost, xk, es = r
        minbase = base + sum(es) / len(es) + 0.75 * info[len(sols) + 1][0] if len(sols) + 1 < len(info) else None
        sols.append((ln, base, xk, es, cost))
        p = np.zeros((PH, PW), bool)
        draw_line(p, ln, size, xs, xk, base, es)
        gink = gink & ~dilate(p, R)
    return sols


def fit(en, U, jp_n):
    ys, xx = np.where(U)
    Ymin, Ymax = ys.min() + PY, ys.max() + 1 + PY
    centre_x = (xx.min() + xx.max() + 1) / 2 + PX
    best = None
    for lines in layout_candidates(en, jp_n):
        n = len(lines)
        pre = (-2.0 if n != jp_n else 0) - (0.5 if n == 1 and jp_n == 2 else 0)
        for R in RINGS:
            bonus = 1.5 if R == 3 else 0
            for xs in (1.0, 0.9, 0.8, 0.75):
                lo, hi, got = 11, 40, None
                while lo < hi:
                    mid = (lo + hi + 1) // 2
                    r = try_layout(lines, mid, xs, R, U, Ymin, Ymax, centre_x)
                    if r:
                        lo, got = mid, r
                    else:
                        hi = mid - 1
                if got is None:
                    r = try_layout(lines, lo, xs, R, U, Ymin, Ymax, centre_x)
                    if r is None:
                        continue
                    got = r
                size = lo
                cap = stack(lines, size, xs)[0][0][0]
                wob = sum(sum(abs(a - b) for a, b in zip(s[3], s[3][1:])) for s in got) / max(1, len(en))
                gap = 0
                for ln, base, xk, es, cost in got:
                    lets_, _, _ = letters(ln, size, xs)
                    offs_, _ = place(ln, size, xs)
                    ink_ = [i for i, l in enumerate(lets_) if l[0] is not None]
                    gap += sum(abs(xk[k] - xk[k - 1] - (offs_[ink_[k]] - offs_[ink_[k - 1]])) for k in range(1, len(ink_)))
                gap /= max(1, len(en))
                score = cap * (0.45 + 0.55 * xs) + pre + bonus - 2.5 * wob - 10.0 * gap
                if best is None or score > best[0]:
                    best = (score, lines, size, xs, R, got, cap, wob)
    return best


def fit_words(en, U, jp_n):
    """fit() without word-breaking gaps, unless only they keep the title readably large."""
    global GAPS
    loose_gaps = GAPS
    loose = fit(en, U, jp_n)
    GAPS = TIGHT
    tight = fit(en, U, jp_n)
    GAPS = loose_gaps
    if tight and (loose is None or tight[2] * tight[3] >= KEEP_SIZE * loose[2] * loose[3]):
        return tight
    return loose


def nudge(best, U, frames, budget=1):
    """Per letter extra x shift (0..budget, cumulative along the line) that leaves fewer letters cut by a reveal
    step. Shifts stay inside the cover."""
    score, lines, size, xs, R, sols, cap, wob = best
    out = []
    for ln, base, xk, es, cost in sols:
        lets, _, _ = letters(ln, size, xs)
        ink = [i for i, l in enumerate(lets) if l[0] is not None]
        cum = 0
        shifts = []

        def ok_at(k, sh):
            mask, bx, top, adv = lets[ink[k]]
            h, w = mask.shape
            x = xk[k] + sh - PX
            y = base + es[k] + round(top) - PY
            ring = dil(mask, R)
            win = U[y - R:y + h + R, x - R:x + w + R]
            return win.shape == ring.shape and not (mask & ~win[R:R + h, R:R + w]).any() \
                and (ring & ~win).sum() <= TOL

        for k, i in enumerate(ink):
            mask, bx, top, adv = lets[i]
            h, w = mask.shape
            opts = []
            for e in range(budget + 1):
                if not all(ok_at(j, cum + e) for j in range(k, len(ink))):
                    continue
                x = xk[k] + cum + e - PX
                y = base + es[k] + round(top) - PY
                ring = dil(mask, R)
                fp = np.zeros((PH, PW), bool)
                fp[y - R:y + h + R, x - R:x + w + R] = ring
                tot = fp.sum()
                part = 0.0
                for fr in frames:
                    v = (fp & fr).sum()
                    if 0 < v < tot:
                        part += 1 + 0.1 * (1 - abs(v / tot - 0.5) * 2)
                opts.append((part + 0.08 * e, e))
            if opts:
                cum += min(opts)[1]
            shifts.append(cum)
        out.append(shifts)
    return out


def compose(best, shifts):
    score, lines, size, xs, R, sols, cap, wob = best
    ink = np.zeros((PH, PW), bool)
    for (ln, base, xk, es, cost), sh in zip(sols, shifts):
        draw_line(ink, ln, size, xs, xk, base, es, sh)
    return ink


def caption(lines, U, pal):
    """Pixel plane (uint8 palette indices, @ plane) with the caption lines in the 3x5 font and a 1 px white ring."""
    ys, xx = np.where(U)
    x0, x1 = xx.min() + PX, xx.max() + 1 + PX
    y0, y1 = ys.min() + PY, ys.max() + 1 + PY
    ink = np.zeros((PH, PW), bool)
    iu = integral(U)
    floor = y0 - 1
    for k, ln in enumerate(lines):
        w = len(ln) * 4 - 1 - 2 * ln.count(" ")
        nominal_y = y0 + (y1 - y0 - 5 - (len(lines) - 1) * 7) // 2 + k * 7
        best = None
        for ring in (1, 0):
            for y in range(max(y0, floor + 1 + (1 if k else 0)), y1 - 4):
                for xq in range(x0, x1 - w + 1):
                    if covered(iu, xq - ring - PX, y - ring - PY, w + 2 * ring, 5 + 2 * ring):
                        c = abs(xq + w / 2 - (x0 + x1) / 2) * 0.5 + abs(y - nominal_y) * 2
                        if best is None or c < best[0]:
                            best = (c, xq, y)
            if best:
                break
        if best is None:
            raise ValueError(f"caption {ln!r} is {w} px and finds no room in the strip ({x1 - x0} px)")
        _, x, top = best
        floor = top + 5
        for ch in ln:
            if ch == " ":
                x += 2
                continue
            gl = F35[ch]
            for j in range(15):
                if gl[j] == "1":
                    ink[top + j // 3 - PY, x + j % 3 - PX] = True
            x += 4
    ring = dilate(ink, 1) & U
    plane = np.zeros((PH, PW), np.uint8)
    plane[ring] = pal * 16 + 15
    plane[ink] = pal * 16 + 1
    return plane


def paint(ink, U, pal, R):
    rings = (pal * 16 + 11, pal * 16 + 15, pal * 16 + 15) if R == 3 else (pal * 16 + 11, pal * 16 + 15)
    layers = gfx.lettering((PW, PH), Image.fromarray((ink * 255).astype(np.uint8)), (0, 0), pal * 16 + 1, (), rings,
                           None)
    plane = np.zeros((PH, PW), np.uint8)
    for colour, m in layers:
        plane[np.array(m) > 0] = colour
    plane[~U] = 0
    return plane


def save(plane, rects, view, retail_png, name):
    """Cut the @ plane to a frame (its OBJ union) and write a PNG shaped like the retail view."""
    ref = Image.open(retail_png)
    W, H = ref.size
    ox, oy = view["origin"]
    keep = region(rects)
    out = np.zeros((H, W), np.uint8)
    for y in range(H):
        for x in range(W):
            ax, ay = x - ox - PX, y - oy - PY
            if 0 <= ax < PW and 0 <= ay < PH and keep[ay, ax]:
                out[y, x] = plane[ay, ax]
    img = Image.fromarray(out, "P")
    img.putpalette(ref.getpalette())
    img.save(OUT / name)


def one(tid):
    global DMAX, RINGS
    DMAX = STEP.get(tid, 6)     # pool workers are reused, so set both for every title
    RINGS = (2,) if tid in THIN else (3, 2)
    en, cap = TITLES[tid]
    title = f"vtr_{tid}"
    v = parse(title)
    cells = sorted(v)
    final = cells[-1]
    pal = v[final]["pal"]
    U = region(v[final]["rects"])
    frames = [region(v[c]["rects"]) for c in cells[1:-1]]
    jp_n = jp_line_count(v)
    best = fit_words(en, U, jp_n)
    if best is None:
        return f"{tid}: NO FIT {en!r}"
    shifts = nudge(best, U, frames)
    ink = compose(best, shifts)
    outside = int((ink & ~U).sum())
    plane = paint(ink, U, pal, best[4])
    for c in cells[1:]:
        save(plane, v[c]["rects"], v[c], SRC / title / f"Bg__{title}.{c}.png", f"Bg__{title}.{c}.png")
    msg = ""
    try:
        cplane = caption(cap, region(v["c00"]["rects"]), v["c00"]["pal"])
        save(cplane, v["c00"]["rects"], v["c00"], SRC / title / f"Bg__{title}.c00.png", f"Bg__{title}.c00.png")
    except ValueError as e:
        msg = f" CAPTION: {e}"
    return (f"{tid}: {best[1]} size {best[2]} xs {best[3]} R {best[4]} cap {best[6]} wobble {best[7]:.2f} "
            f"jp_lines {jp_n} outside {outside}{msg}")


# ---- Bg/vtr_all: the Skip button (c00, c01) and the three move-kind labels (c03..c05, shared by 6 palettes)

def text_mask(text, w, h, cx, cy, maxw, maxh):
    """Crisp L mask (w x h) of `text` in Lilita One, the largest size inside maxw x maxh, centred on cx,cy."""
    best = None
    for size in range(40, 7, -1):
        font = ImageFont.truetype(str(FONT), size * SS)
        box = font.getbbox(text)
        if (box[2] - box[0]) / SS <= maxw and (box[3] - box[1]) / SS <= maxh:
            best = (size, font, box)
            break
    size, font, box = best
    big = Image.new("L", (w * SS, h * SS), 0)
    ImageDraw.Draw(big).text((int(cx * SS - (box[0] + box[2]) / 2), int(cy * SS - (box[1] + box[3]) / 2)), text,
                             font=font, fill=255)
    m = big.resize((w, h), Image.Resampling.BOX).point(lambda v: 255 if v > 127 else 0)
    return m, size


def clear_text(a, ring):
    """Zero the retail text: whatever a flood from outside cannot reach without crossing a `ring` pixel."""
    h, w = a.shape
    reach = np.zeros((h + 2, w + 2), bool)
    free = np.ones((h + 2, w + 2), bool)
    free[1:-1, 1:-1] = a != ring
    stack = [(0, 0)]
    reach[0, 0] = True
    while stack:
        y, x = stack.pop()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            yy, xx = y + dy, x + dx
            if 0 <= yy < h + 2 and 0 <= xx < w + 2 and free[yy, xx] and not reach[yy, xx]:
                reach[yy, xx] = True
                stack.append((yy, xx))
    text = ~reach[1:-1, 1:-1] & (a != 0)
    out = a.copy()
    out[text] = 0
    return out, text


def drop_specks(a, n):
    """Zero every 8-connected group of non-zero pixels smaller than n."""
    h, w = a.shape
    seen = np.zeros(a.shape, bool)
    for y in range(h):
        for x in range(w):
            if a[y, x] and not seen[y, x]:
                seen[y, x] = True
                st, pts = [(y, x)], []
                while st:
                    yy, xx = st.pop()
                    pts.append((yy, xx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            ny, nx = yy + dy, xx + dx
                            if 0 <= ny < h and 0 <= nx < w and a[ny, nx] and not seen[ny, nx]:
                                seen[ny, nx] = True
                                st.append((ny, nx))
                if len(pts) < n:
                    for yy, xx in pts:
                        a[yy, xx] = 0
    return a


def vtr_all():
    v = parse("vtr_all")
    todo = [("c00", "Skip", None), ("c01", "Skip", None)]
    for pal in range(6):                      # six palettes of the same three labels share their tiles
        for n, text in enumerate(("Normal", "Super V", "Signature")):
            todo.append((f"c{3 + 3 * pal + n:02d}", text, pal * 16 + 15))
    for cell, text, ring in todo:
        retail = SRC / "vtr_all" / f"Bg__vtr_all.{cell}.png"
        im = Image.open(retail)
        a = np.array(im)
        H, W = a.shape
        if ring is None:                      # the Skip button is all lettering: clear the whole cell
            text_px = a != 0
            a = np.zeros_like(a)
        else:
            a, text_px = clear_text(a, ring)
        ys, xs = np.where(text_px)
        cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
        if ring is None:
            m, size = text_mask(text, W, H, cx, cy - 1, 36, 15)
            cols = dict(ink=248, rings=(241, 252))
        else:
            m, size = text_mask(text, W, H, cx, cy, 58, 21)
            cols = dict(ink=ring - 12, rings=(ring, ring))
        if ring is not None:                  # drop the swoosh pieces that sat behind the old text, then specks
            mx0, my0, mx1, my1 = m.getbbox()
            a[:, max(0, mx0 - 4):mx1 + 4] = 0
            a = drop_specks(a, 40)
        layers = gfx.lettering((W, H), m, (0, 0), cols["ink"], (), cols["rings"], None)
        for colour, lm in layers:
            a[np.array(lm) > 0] = colour
        img = Image.fromarray(a, "P")
        img.putpalette(im.getpalette())
        img.save(OUT / f"Bg__vtr_all.{cell}.png")
        print(f"vtr_all {cell}: {text!r} size {size}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:] == ["vtr_all"]:
        vtr_all()
        return
    ids = [t for t in TITLES if not sys.argv[1:] or t in sys.argv[1:]]
    with Pool(min(12, len(ids))) as pool:
        for line in pool.imap(one, ids):
            print(line, flush=True)
    vtr_all()


if __name__ == "__main__":
    main()
