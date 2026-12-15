"""Turn review reports (work/review/<batch>.md, tools/review.py) into fixes and polish items.

    python -X utf8 tools/apply_review.py b025 [b026 ..]

Critical and Important lines (`id - JP gist - problem - suggested EN`) become work/review/<batch>.fix.tsv rows
(id<TAB>suggested EN, typographic quotes straightened) for `batches.py fix`; Minor lines are appended to
docs/polish.md as `- [ ] id - note` unless that id is already listed there. Lines whose id is not in the batch or
that carry no suggestion are printed for a manual look. Run after `batches.py merge <batch>`.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "work/review"
POLISH = ROOT / "docs/polish.md"
STRAIGHT = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "—": "--",
                          "–": "-"})


def parse(report):
    """{section: [(id, note, suggestion)]} for Critical, Important, Minor."""
    out, section = {"Critical": [], "Important": [], "Minor": []}, None
    for line in report.splitlines():
        if m := re.match(r"#+\s*(Critical|Important|Minor)", line):
            section = m[1]
            continue
        if line.startswith("#"):
            section = None if line.lstrip("#").strip().startswith("Assessment") else section
            continue
        m = re.match(r"\s*[-*]?\s*`?([A-Za-z0-9_]+#[0-9a-f]+)`?\s+-\s+(.*)", line.strip())
        if section and m:
            note = m[2].strip()
            parts = note.rsplit(" - ", 1)
            suggestion = parts[1].strip().strip("`").translate(STRAIGHT) if len(parts) == 2 else ""
            out[section].append((m[1], note, suggestion))
    return out


def main(batches):
    polish = POLISH.read_text(encoding="utf-8") if POLISH.exists() else "# Polish pass\n\nMinor review notes; tick each `[x]` when fixed or `waived: reason`.\n\n"
    listed = set(re.findall(r"^- \[[ x]\] (\S+)", polish, re.M))
    for b in batches:
        ids = {line.split("\t")[0] for line in (ROOT / f"work/tl/{b}.tsv").read_text(encoding="utf-8").splitlines() if line}
        found = parse((REVIEW / f"{b}.md").read_text(encoding="utf-8"))
        fixes = []
        for sec in ("Critical", "Important"):
            for i, note, sug in found[sec]:
                if i in ids and sug:
                    fixes.append(f"{i}\t{sug}")
                else:
                    print(f"{b}: manual {sec}: {i} - {note}")
        (REVIEW / f"{b}.fix.tsv").write_text("".join(f + "\n" for f in fixes), encoding="utf-8", newline="\n")
        for i, note, _ in found["Minor"]:
            if i not in listed:
                polish += f"- [ ] {i} - {note.translate(STRAIGHT)}\n"
                listed.add(i)
        print(f"{b}: {len(fixes)} fixes, {len(found['Minor'])} minor")
    POLISH.write_text(polish, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
