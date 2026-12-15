"""Turn review reports (work/review/<batch>.md, tools/review.py) into fixes and polish items.

    python -X utf8 tools/apply_review.py b025 [b026 ..]

Critical and Important lines (`ids - JP gist - problem - suggested EN`, ids one id or a group, see
tools/review_audit.py) become work/review/<batch>.fix.tsv rows (id<TAB>suggested EN for every id of the group,
typographic quotes straightened) for `batches.py fix`; Minor lines are appended to docs/polish.md as
`- [ ] ids - note` unless their first id is already listed there. A Critical/Important line with a range, words in
its id list or no id, an id outside the batch, or no suggestion is printed as `manual` and makes the exit status 1:
resolve it by hand, then record it in docs/review-dispositions.tsv (tools/review_audit.py reconciles them all).
Run after `batches.py merge <batch>`.
"""
import re
import sys
from pathlib import Path

from review_audit import STRAIGHT, parse

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"
POLISH = ROOT / "docs/polish.md"


def main(batches):
    polish = POLISH.read_text(encoding="utf-8") if POLISH.exists() else "# Polish pass\n\nMinor review notes; tick each `[x]` when fixed or `waived: reason`.\n\n"
    listed = set(re.findall(r"^- \[[ x]\] `?(\S+?)`?[ ,]", polish, re.M))
    manual = 0
    for b in batches:
        ids = {line.split("\t")[0] for line in (ROOT / f"work/tl/{b}.tsv").read_text(encoding="utf-8").splitlines() if line}
        found = parse((REVIEW / f"{b}.md").read_text(encoding="utf-8"))
        fixes = []
        for sec in ("Critical", "Important"):
            for f in found[sec]:
                good = [i for i in f["ids"] if i in ids]
                if f["suggestion"] and good and len(good) == len(f["ids"]):
                    fixes += [f"{i}\t{f['suggestion']}" for i in good]
                else:
                    manual += 1
                    print(f"{b}: manual {sec} (line {f['line']}): {f['raw']}")
        (REVIEW / f"{b}.fix.tsv").write_text("".join(f + "\n" for f in fixes), encoding="utf-8", newline="\n")
        for f in found["Minor"]:
            key = f["ids"][0] if f["ids"] else f"{b}:L{f['line']}"
            if key not in listed:
                polish += f"- [ ] {', '.join(f['ids']) or key} - {f['note'].translate(STRAIGHT)}\n"
                listed.add(key)
        print(f"{b}: {len(fixes)} fixes, {len(found['Minor'])} minor")
    POLISH.write_text(polish, encoding="utf-8", newline="\n")
    if manual:
        print(f"{manual} Critical/Important line(s) need a manual fix and a docs/review-dispositions.tsv row")
    return 1 if manual else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
