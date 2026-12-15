"""Reconcile every Critical/Important review finding with the merged script.

    python -X utf8 tools/review_audit.py            audit; exit 1 on any open finding or unparsed line
    python -X utf8 tools/review_audit.py --list     also print every finding with its state

Reads the batch reports in work/review/bNNN.md (tools/review.py) and the text each one reviewed
(work/review/bNNN.pairs.txt). A finding line is `ids - JP gist - problem - suggested EN`, where ids is one id or a
group: `arm9#11e9ac, arm9#11e9e8`, `arm9#11e9ac, #11e9e8` (prefix carried over), `a and b`. Each id of a finding is
  applied    the script's English is the suggestion, or
  disposed   docs/review-dispositions.tsv has a row `id<TAB>fixed|waived<TAB>reason`. `fixed` means the English was
             corrected another way and must differ from the text the reviewer saw; `waived` keeps it, with a reason.
A finding line that names a range (`#1242-1258`), words in its id list ("and all variants") or no id at all is
`manual`: it needs a row keyed `bNNN:L<line>` in the dispositions file. Any Critical/Important line this parser can't
read is an error, never skipped. Dispositions whose finding is gone are reported as stale (error).
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"
DISPOSITIONS = ROOT / "docs/review-dispositions.tsv"
STRAIGHT = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "—": "--", "–": "-"})
FULL = r"[A-Za-z0-9_]+#[0-9a-f]+"
TOKEN = re.compile(rf"`?({FULL}|#[0-9a-f]+)`?")
SEP = re.compile(r"\s*(?:,|\band\b|&)\s*")
NONE = re.compile(r"(?i)^[-*]?\s*(none|no (critical|important) (issues|findings))\.?$")


def split_ids(head):
    """ids from an id-list head, or None when it holds anything but ids and separators (ranges, words)."""
    ids, prefix = [], None
    for part in SEP.split(head.strip().strip("`").strip()):
        part = part.strip().strip("`")
        if not part:
            continue
        m = re.fullmatch(rf"({FULL})|#([0-9a-f]+)", part)
        if not m:
            return None
        if m[1]:
            ids.append(m[1])
            prefix = m[1].split("#")[0]
        elif prefix:
            ids.append(f"{prefix}#{m[2]}")
        else:
            return None
    return ids or None


def parse(report):
    """{section: [finding]} for Critical, Important, Minor. A finding is a dict: line, ids (list, empty for
    manual), note, suggestion, raw. Critical/Important lines that are neither findings nor 'None' are manual."""
    out, section = {"Critical": [], "Important": [], "Minor": []}, None
    for n, line in enumerate(report.splitlines(), 1):
        if m := re.match(r"#+\s*(Critical|Important|Minor)", line):
            section = m[1]
            continue
        if line.startswith("#"):
            section = None
            continue
        s = line.strip()
        if not section or not s or NONE.match(s):
            continue
        body = re.sub(r"^[-*]\s+", "", s)
        head, sep, rest = body.partition(" - ")
        ids = split_ids(head) if sep else None
        if ids is None and section == "Minor" and not TOKEN.match(body):
            continue  # free prose under Minor carries no fix
        note = rest.strip() if ids else body
        parts = note.rsplit(" - ", 1)
        sug = parts[1].strip().strip("`").translate(STRAIGHT) if ids and len(parts) == 2 else ""
        out[section].append({"line": n, "ids": ids or [], "note": note, "suggestion": sug, "raw": s})
    return out


def reviewed_text(batch):
    """{id: English the reviewer saw} from the batch's pairs file (`>> id | jp` then the English line)."""
    p = REVIEW / f"{batch}.pairs.txt"
    seen, lines = {}, p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    for i, line in enumerate(lines[:-1]):
        if m := re.match(rf"\s*(?:>>)?\s*({FULL}) \|", line):
            seen.setdefault(m[1], lines[i + 1].strip())
    return seen


def script_english():
    en = {}
    for p in (ROOT / "script").rglob("*.json"):
        for e in json.loads(p.read_text(encoding="utf-8")).get("entries", []):
            en[e["id"]] = e.get("en") or ""
    return en


def load_dispositions():
    rows, errors = {}, []
    if not DISPOSITIONS.exists():
        return rows, errors
    for n, line in enumerate(DISPOSITIONS.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) != 3 or cols[1] not in ("fixed", "waived") or not cols[2].strip():
            errors.append(f"{DISPOSITIONS.name}:{n}: need key<TAB>fixed|waived<TAB>reason: {line!r}")
            continue
        rows[cols[0]] = (cols[1], cols[2])
    return rows, errors


def main(argv):
    if not REVIEW.is_dir():
        print(f"review_audit: {REVIEW} is missing; the batch reports are needed to reconcile findings")
        return 1
    en = script_english()
    disp, errors = load_dispositions()
    used, counts = set(), {"applied": 0, "fixed": 0, "waived": 0, "manual": 0}
    for md in sorted(REVIEW.glob("b[0-9]*.md")):
        batch = md.stem
        seen = reviewed_text(batch)
        found = parse(md.read_text(encoding="utf-8"))
        for sec in ("Critical", "Important"):
            for f in found[sec]:
                if not f["ids"]:
                    key = f"{batch}:L{f['line']}"
                    if key in disp:
                        used.add(key)
                        counts["manual"] += 1
                    else:
                        errors.append(f"{batch}:{f['line']}: {sec} line needs a manual disposition ({key}): "
                                      f"{f['raw'][:160]}")
                    continue
                for i in f["ids"]:
                    cur = en.get(i)
                    if cur is None:
                        errors.append(f"{batch}:{f['line']}: {sec} {i}: id not in script/")
                        continue
                    state = None
                    if f["suggestion"] and cur.translate(STRAIGHT) == f["suggestion"]:
                        state = "applied"
                    elif i in disp:
                        used.add(i)
                        state = disp[i][0]
                        if state == "fixed" and i in seen and cur == seen[i]:
                            errors.append(f"{batch}:{f['line']}: {i} marked fixed but still reads as reviewed: "
                                          f"{cur!r}")
                            continue
                    if state is None:
                        errors.append(f"{batch}:{f['line']}: {sec} {i} open: script {cur!r}, "
                                      f"suggested {f['suggestion']!r}")
                        continue
                    counts[state] += 1
                    if "--list" in argv:
                        print(f"{state:8} {batch} {i}")
    for key in sorted(set(disp) - used):
        errors.append(f"{DISPOSITIONS.name}: stale row {key}: no open finding uses it")
    for e in errors:
        print(e)
    print("review_audit:", ", ".join(f"{k} {v}" for k, v in counts.items()), f"errors {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
