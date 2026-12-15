"""Line layout for English in this game's windows, shared by batches.py (checks) and the English build (insertion).

Script English is stored as paragraphs. Hard breaks are the game's own codes (@n in IKA fields, {br} in ARM9 text);
everything else is word-wrapped here at the window's measured cell budget (docs/boxes.tsv). A cell is one stock ASCII
glyph (5 px); a full-width CP932 glyph takes two. Placeholders count at the widest value the game substitutes.
"""
import re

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


def cells(text):
    """Display width of text in cells, placeholders at their widest."""
    total = 0
    for m in PIECE.finditer(text):
        s = m[0]
        if len(s) > 1 or s == "}":
            total += placeholder(s)
        else:
            total += 1 if " " <= s <= "~" else 2
    return total


def hard_lines(text):
    """Split at the game's own break codes."""
    return re.split("|".join(re.escape(b) for b in BREAKS), text)


def _greedy_wrap(words, width):
    lines, line = [], ""
    for word in words:
        trial = f"{line} {word}" if line else word
        if line and cells(trial) > width:
            lines.append(line)
            line = word
        else:
            line = trial
    lines.append(line)
    return lines


def wrap(text, width):
    """Balanced word wrap of each hard line at width cells (narrowest target width keeping the greedy row count).
    A word wider than the box stays whole (the check flags it unless it is a multi-line runtime placeholder)."""
    out = []
    for para in hard_lines(text):
        words = para.split(" ")
        base = _greedy_wrap(words, width)
        if len(base) <= 1:
            out.extend(base)
            continue
        lo = max(cells(w) for w in words)
        hi = width
        best = base
        while lo <= hi:
            mid = (lo + hi) // 2
            cand = _greedy_wrap(words, mid)
            if len(cand) <= len(base):
                best = cand
                hi = mid - 1
            else:
                lo = mid + 1
        out.extend(best)
    return out


def rendered_lines(lines, width):
    """Row count after the game self-wraps any line holding a placeholder wider than width (e.g. &v or %a in contest)."""
    if not width:
        return len(lines)
    return sum(max(1, (cells(line) + width - 1) // width) for line in lines)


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


def layout(text, width, wraps=True):
    """The lines the window shows: wrapped for self/stored windows, hard breaks only for one-line fields."""
    return wrap(text, width) if wraps and width else hard_lines(text)
