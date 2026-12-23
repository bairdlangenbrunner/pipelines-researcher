#!/usr/bin/env python3
"""Undo the "0 publishers" tier demotion in discovery stores (staged_new.json).

Until 2026-12-18 merge_discovery_shards.py passed each candidate's {ref column: [urls]} dict
to merge_qc.independence_qc, which iterated the column NAMES as if they were URLs. Every
candidate staged `high` came out `medium` with the note
"[QC] tier high -> medium (N surviving ref(s) from 0 publisher(s); high needs at least one
surviving ref)", and every `independent: true` claim was flipped to false the same way.

This repairs those candidates in place, without re-merging (a re-merge rebuilds the store from
the shards and would drop `applied` marks and alias conversions): it recomputes tier and
independence from the candidate's real ref URLs, starting from what the bogus note proves the
shard claimed, and removes the bogus note text. Nothing else in the file changes.

    python scripts/repair_discovery_tiers.py            # report
    python scripts/repair_discovery_tiers.py --apply    # write
"""
import argparse, glob, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_notes import clean_store  # noqa: E402
from merge_qc import independence_qc  # noqa: E402

BOGUS = re.compile(r"\s*\[QC\] ([^\[]*?on [1-9]\d* surviving ref\(s\) from 0 publisher\(s\)[^\[]*?)(?=\s*\[QC\]|$)")   # 0 refs = a true message
TIER_MSG = "tier high -> medium"
INDEP_MSG = "independent=yes claimed"


def repair(c):
    # the message lives in qc_log since 2026-12-23, in the notes of older stores
    notes = " ".join([c.get("researcher_notes") or "", *(c.get("qc_log") or [])]).strip()
    m = BOGUS.search(notes)
    if not m:
        return None
    msg = m.group(1)
    tier0 = "high" if TIER_MSG in msg else c.get("tier", "")
    indep0 = True if INDEP_MSG in msg else c.get("independent", False)
    clean = (notes[:m.start()] + notes[m.end():]).strip()
    urls = [u for us in (c.get("refs") or {}).values() for u in (us if isinstance(us, list) else [us])]
    tier, indep, clean = independence_qc(urls, tier0, indep0, clean)
    before = (c.get("tier"), c.get("independent"))
    c["tier"], c["independent"], c["researcher_notes"] = tier, indep, clean
    c.pop("qc_log", None)
    clean_store(c)          # what is left of the old messages goes back to qc_log
    return before, (tier, indep)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--root", default="batches")
    a = ap.parse_args()
    total = 0
    for f in sorted(glob.glob(f"{a.root}/**/staged_new.json", recursive=True)):
        raw = open(f, encoding="utf-8").read()
        if not BOGUS.search(raw):
            continue
        d = json.loads(raw)
        n = 0
        for c in d.get("candidates", []):
            r = repair(c)
            if r:
                n += 1
                print(f"{f}\t{c.get('slug')}\t{r[0]} -> {r[1]}")
        total += n
        if n and a.apply:
            indent = 1 if raw.startswith("{\n ") and not raw.startswith("{\n  ") else 2
            open(f, "w", encoding="utf-8").write(json.dumps(d, indent=indent, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""))
    print(f"# {total} candidate(s) {'repaired' if a.apply else 'to repair (dry run)'}")


if __name__ == "__main__":
    main()
