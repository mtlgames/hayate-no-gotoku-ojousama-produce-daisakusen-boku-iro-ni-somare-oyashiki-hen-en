"""Line layout for English in this game's windows, shared by batches.py (checks) and the English build (insertion).

Script English is stored as paragraphs. Hard breaks are the game's own codes (@n in IKA fields, {br} in ARM9 text);
everything else is word-wrapped here at the window's measured cell budget (docs/boxes.tsv). A cell is one stock ASCII
glyph (5 px); a full-width CP932 glyph takes two. Placeholders count at the widest value the game substitutes.
"""
import math
import re

import vwf

TOKEN = re.compile(r"@[A-Za-z0-9]|&[A-Za-z0-9]|%[12amn](?![A-Za-z0-9])|\{br\}|\{3|\}")  # IKA @/&/% codes, ARM9 newline, {3...}
BREAKS = ("@n", "@N", "{br}")
PRINTF = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?[cdiouxXeEfgGs]")
# Widest English the game can put in a placeholder: names come from the speaker/name tables (18-cell field, longest
# full name 16), @1-@6 contestant names ("Hermione-ojousama" = 17), %1/%2 butler name (12), %a venue ("Hakuo Academy
# Auditorium" = 24), %m/%n outfit (20), &0-&6/&a-&k appeal types ("Tsundere"/"Graceful" = 8), &v/&w appeal name (30).
EXPAND = {
    "@p": 20,  # the entered player name: 10 fullwidth characters, 2 cells each (phase 8 stress saves)
    "@l": 16, "@t": 16,
    "@j": 8,  # the selected character's given name (Hinagiku, Hermione); seen in phase 8 viewer QA
    **{f"@{d}": 17 for d in "123456789"},
    "%1": 12, "%2": 12, "%a": 24, "%m": 20, "%n": 20,
    "&v": 30, "&w": 30,
    **{f"&{k}": 8 for k in "0123456abcdfghijk"},
}


def placeholder(code):
    """Cells a code or printf conversion draws (0 for layout codes)."""
    if code in EXPAND:
        return EXPAND[code]
    if m := PRINTF.fullmatch(code):
        if code.endswith("s"):
            return 16
        digits = re.search(r"\d+", code[1:])
        return int(digits[0]) if digits else 5
    return 0


PIECE = re.compile(TOKEN.pattern + "|" + PRINTF.pattern + "|.", re.S)


ADVANCE = vwf.advances()  # px per printable ASCII glyph (fonts/latin9.txt); the retail glyph advanced 5 px
# English is proportional (tools/vwf.py), so a row's width is its pixels / 5 against the same cell budgets and may be
# fractional. Windows that also count characters (the engine splits the row itself by count, or draws byte pairs)
# must fit both; the banner is drawn by the firmware font, one cell per character.
BOTH = {"choice", "contest", "appeal", "appeal-title"}
COUNT = {"banner"}


def mode(box):
    return "count" if box is None or box in COUNT else "both" if box in BOTH else "px"


def count_cells(text):
    """Display width of text in cells at one cell per ASCII character, placeholders at their widest."""
    total = 0
    for m in PIECE.finditer(text):
        s = m[0]
        if len(s) > 1 or s == "}":
            total += placeholder(s)
        else:
            total += 1 if " " <= s <= "~" else 2
    return total


def px_width(text):
    """Pixels the proportional font draws for text; placeholders at their widest, 5 px per cell."""
    total = 0
    for m in PIECE.finditer(text):
        s = m[0]
        if len(s) > 1 or s == "}":
            total += placeholder(s) * 5
        else:
            total += ADVANCE[s] if s in ADVANCE else 10
    return total


def cells(text, box=None):
    """Display width of text in cells (5 px), placeholders at their widest. With a box, by that window's measure."""
    how = mode(box)
    if how == "count":
        return count_cells(text)
    px = px_width(text) / 5
    return px if how == "px" else max(px, count_cells(text))


def hard_lines(text):
    """Split at the game's own break codes."""
    return re.split("|".join(re.escape(b) for b in BREAKS), text)


def _greedy_wrap(words, width, box=None):
    lines, line = [], ""
    for word in words:
        trial = f"{line} {word}" if line else word
        if line and cells(trial, box) > width + EPS:
            lines.append(line)
            line = word
        else:
            line = trial
    lines.append(line)
    return lines


EPS = 1e-9


def wrap(text, width, box=None):
    """Balanced word wrap of each hard line at width cells (narrowest target width, in 1 px steps, keeping the greedy
    row count). A word wider than the box stays whole (the check flags it unless it is a multi-line placeholder)."""
    out = []
    for para in hard_lines(text):
        words = para.split(" ")
        base = _greedy_wrap(words, width, box)
        if len(base) <= 1:
            out.extend(base)
            continue
        lo = math.ceil(max(cells(w, box) for w in words) * 5 - EPS)
        hi = round(width * 5)
        best = base
        while lo <= hi:
            mid = (lo + hi) // 2
            cand = _greedy_wrap(words, mid / 5, box)
            if len(cand) <= len(base):
                best = cand
                hi = mid - 1
            else:
                lo = mid + 1
        out.extend(best)
    return out


def rendered_lines(lines, width, box=None):
    """Row count after the game self-wraps any line holding a placeholder wider than width (e.g. &v or %a in contest)."""
    if not width:
        return len(lines)
    return sum(max(1, math.ceil(cells(line, box) / width - EPS)) for line in lines)


def appeal_list_lines(text, width=20):
    """Exact line layout of the patched ARM9 appeal-list renderer (0x0208DD64).

    Strings <= width cells stay on one line; longer strings split at the space in 1..width
    (both lines non-empty) minimizing max(L1, L2) (ties pick longer L1). Falls back to the
    last space <= width, else returns [text] (unwrappable -> rejected by lint/insert/boxes)."""
    if cells(text) <= width:
        return [text]
    best, best_score, fallback = -1, width + 1, -1
    col = 0
    for i, ch in enumerate(text):
        if ch == " " and 1 <= col <= width and i < len(text) - 1:
            fallback = i
            l2 = cells(text[i + 1:])
            score = max(col, l2)
            if score <= best_score:
                best_score = score
                best = i
        col += 1 if " " <= ch <= "~" else 2
        if col > width:
            break
    split = best if best >= 0 else fallback
    if split >= 0:
        return [text[:split], text[split + 1:]]
    return [text]


def layout(text, width, wraps=True, box=None):
    """The lines the window shows: wrapped for self/stored windows, hard breaks only for one-line fields."""
    return wrap(text, width, box) if wraps and width else hard_lines(text)
