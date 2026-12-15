"""Line layout for English in this game's windows, shared by batches.py (checks) and the English build (insertion).

Script English is stored as paragraphs. Hard breaks are the game's own codes (@n in IKA fields, {br} in ARM9 text);
everything else is word-wrapped here at the window's measured cell budget (docs/boxes.tsv). A cell is one stock ASCII
glyph (5 px); a full-width CP932 glyph takes two. Placeholders count at the widest value the game substitutes.
"""
import re

TOKEN = re.compile(r"@[A-Za-z0-9]|\{br\}|\{3|\}")  # IKA @ codes, ARM9 newline, contest {3...} style span
BREAKS = ("@n", "@N", "{br}")
PRINTF = re.compile(r"%[-+ 0#]*\d*(?:\.\d+)?[cdiouxXeEfgGs]")
# Widest English the game can put in a placeholder: names come from the speaker/name tables (18-cell field, longest
# full name 16), the greeting @t from the six arm9 greetings, digits from contest substitutions (names, fan counts).
EXPAND = {"@p": 16, "@l": 16, "@t": 16, **{f"@{d}": 16 for d in "123456789"}}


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


def wrap(text, width):
    """Greedy word wrap of each hard line at width cells. A word wider than the box stays whole (the check flags it)."""
    out = []
    for para in hard_lines(text):
        line = ""
        for word in para.split(" "):
            trial = f"{line} {word}" if line else word
            if line and cells(trial) > width:
                out.append(line)
                line = word
            else:
                line = trial
        out.append(line)
    return out


def layout(text, width, wraps=True):
    """The lines the window shows: wrapped for self/stored windows, hard breaks only for one-line fields."""
    return wrap(text, width) if wraps and width else hard_lines(text)
