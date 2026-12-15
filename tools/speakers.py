"""Write work/tl/speakers.fix.tsv: English for every IKA speaker field (3E), from the glossary's short names.

    python -X utf8 tools/speakers.py && python -X utf8 tools/batches.py fix work/tl/speakers.fix.tsv

The 14 speaker values are names, not prose; one table keeps all 14,805 fields identical to glossary.md.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"ワタル": "Wataru", "マリア": "Maria", "ナギ": "Nagi", "咲夜": "Sakuya", "ヒナギク": "Hinagiku", "サキ": "Saki",
         "伊澄": "Isumi", "歩": "Ayumu", "雪路": "Yukiji", "泉": "Izumi", "ハーマイオニー": "Hermione", "ハヤテ": "Hayate",
         "伝説の樹": "Legendary Tree", "？？？": "???"}


def main():
    rows = []
    for path in sorted((ROOT / "script/ika").glob("*.json")):
        for e in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            if e["role"] == "speaker":
                rows.append(f"{e['id']}\t{NAMES[e['jp']]}")
    out = ROOT / "work/tl/speakers.fix.tsv"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows)} speaker rows in {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
