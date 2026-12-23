#!/usr/bin/env python3
"""Keep the engine's own messages out of the notes a person reads (Baird 2026-12-23, P2609).

The merge scripts used to append their bookkeeping to `researcher_notes`
("[QC] tier high -> medium (0 surviving ref(s) from 0 publisher(s) ...)"), and repair passes added
"[ORCHESTRATOR AUDIT ...]", "[reclass ...]" and the like. A reviewer cannot use any of it. This
module moves that text to `qc_log`, a list on the same record that no page or workbook shows, and
keeps every human sentence around it. The few messages that carry a fact a reviewer needs (a value
was left out because its source failed, no source names the pipeline) become one plain sentence.
Nothing is lost: the original wording is always in `qc_log`.

    from clean_notes import split_note, clean_store
    python scripts/clean_notes.py            # dry run over batches/*/staging
    python scripts/clean_notes.py --apply    # rewrite the staged files in place, format kept
"""
import argparse
import collections
import glob
import json
import re
import sys

NOTE_FIELDS = ("researcher_notes", "note", "staged_note", "recommendation")

# [QC] messages, matched at the start of the text after the tag. (pattern, plain sentence or None)
_REF = r"(?:ref\(s\)|refs?)"
_QC = [
    # tier and independence arithmetic: the confidence shown on the card already says it
    (r"(?:independent=yes claimed on|tier (?:high|medium|low) ?-> ?(?:high|medium|low))(?:[^.()]|\([^()]*(?:\([^()]*\)[^()]*)*\))*\.", None),
    (r"tier (?:high|medium) ?-> ?(?:medium|low): only \d+ verified ref[^.]*\.", None),
    (r"tier high->medium: [^.]*\.", None),
    (r"no verified ref names this pipeline \(name_found=false on all\)[^.]*\.",
     "None of the sources could be confirmed to name this pipeline."),
    (r"relevance unrecorded \(no name_found on any verification\)\.", None),
    (r"no verified corroborating ref -> \w+\.", None),
    (r"dropped unverified ref\(s\)\.", "A proposed source was left out because it could not be confirmed."),
    (r"dropped (?P<c>[^.()]+?) \(ref did not verify\)\.", "{c} was left out because its source could not be confirmed."),
    (r"downgraded to UNRESOLVED: no proposed ref both resolves AND contains the value \([^)]*\)\.",
     "No source was found that states this value."),
    (r"new_row with zero verified refs -> monitor\.", "No source for this pipeline could be confirmed yet."),
    (r"change proposed without a verified ref -> unclear\.", "A change was suggested, but no source confirmed it."),
    (r"change proposed with no pasteable value -> unclear\.", None),
    (r"ShelvedCancelledType '[^']*' -> '[^']*' \(live-column vocab\)\.", None),
    (r"set ShelvedCancelledType=inferred \(dormancy-rule change\)\.", None),
    (r"set (?P<k>Shelved|Cancelled)Year=(?P<y>\d+) \(newest dated source (?P<e>\d+) plus the (?P<n>\d)-year quiet period[^)]*\)\.",
     "The {k} year is {y}: the newest dated source is from {e}, plus a {n}-year quiet period."),
    (r"the (?P<n>\d)-year quiet period after (?P<e>\d+) ends in (?P<y>\d+); the dormancy rule is not met yet\.",
     "The newest source is from {e}, so the {n}-year quiet period ends in {y} and has not passed yet."),
    (r"proposed_changes (?:was|read)\b(?:[^.']|'[^']*'|\.(?=\S))*\.", None),
    (r"(?:renamed|dropped) [\w ]*key(?:\(s\))? [^:]*? -> '[^']*'\.", None),
    (r"dropped contested key\(s\) with no cell on this record's paste surface: (?P<c>\w+)='(?P<v>[^']*)'\.",
     "Sources disagree on {c}: {v}."),
    (r"dropped [\w ]*key\(s\) with no cell on this record's paste surface: (?P<v>(?:[^']|'[^']*')*?)\.(?=\s|$)",
     "Also found, with no column of its own: {v}."),
    (r"dropped \d+ GEM/banned/non-URL ref\(s\): \S+(?:, \S+)*", None),
    (r"(?:verdict was empty with concern_type|refs read from off-schema)[^.]*\.", None),
    (r"UNRESOLVED record proposed (?:[^.']|'[^']*'|\.(?=\S))*\.", None),
]
_QC = [(re.compile(p), s) for p, s in _QC]

# bracketed labels: the whole bracket is bookkeeping
_DROP_BRACKET = re.compile(
    r"\[(?:reclass \d|SCHEMA NORMALIZED|ENTITY NORMALIZED|QC \d{4}-\d\d-\d\d: single-origin|"
    r"Baird \d{4}-\d\d-\d\d, precise-value rule|OWNER STYLE \d|orchestrator: contains_value|"
    r"orchestrator \d{4}-\d\d-\d\d: (?:name_found set|contested \w+ was prose))")
# bracketed labels: only the label goes, the text inside stays
_OPEN_BRACKET = re.compile(
    r"\[(?:INDEPENDENCE ADJUDICATED at merge \d{4}-\d\d-\d\d, orchestrator: independent true -> false\.|"
    r"gate M fix \d{4}-\d\d-\d\d: (?:contested |values )?(?P<col>[\w/% ]+?) was narrative, now a bare candidate; original text:|"
    r"ref_recheck \d{4}-\d\d-\d\d:|[Oo]rchestrator \d{4}-\d\d-\d\d:|Baird \d{4}-\d\d-\d\d:)")
# a bare label with the message after it
_LABEL = re.compile(r"\[(?:ORCHESTRATOR AUDIT|BAIRD RULING|orchestrator QC|orchestrator|repair|banned-source strip) \d{4}-\d\d-\d\d\]\s*"
                    r"|(?:\|\s*)?\bORCHESTRATOR \d{4}-\d\d-\d\d(?:, sweep 7\(a\) (?:correction\.|review:)|:) ")
_LOAD = {"REF_UNSUPPORTED": "The recorded source opens but does not state this value.",
         "REF_BLOCKED": "The recorded source could not be opened.",
         "DEAD_LINK": "The recorded source is no longer online."}
_SEARCHED = re.compile(r"found NOT to state (?:this unit's value were|the value): (?P<u>https?://[^\s);]+(?:[,;] https?://[^\s);]+)*)")
# messages behind a bare label that are bookkeeping from end to end
_AUDIT = [re.compile(p) for p in (
    r"tier demoted .*?(?:All EIA releases are ONE origin\.|nothing is verified-corroborated\.|only the confidence claim is corrected\.|The evidence is unchanged\.|\(\w[^)]*\)\.(?=\s*(?:\||\[|\n|$)))",
    r"tier (?:'[^']*'|\w+) -> \w+(?:, independent -> \w+)?\. This record is UNRESOLVED .*?asserts a source\.(?: `low` is what .*? slice use\.)?",
    r"tier/independent corrected .*?(?:still ONE origin\.+|to be counted over\.)",
    r"EIA workbook URL canonicalized .*?un-underscored file\.",
    r"EIA citation repaired: .*?Excel row recorded\.",
    r"name_found corrected .*?(?=\s*(?:\||\[|\n|$))",
    r"[Cc]oncern_type re-keyed .*?(?=\s*(?:\||\[|\n|$))",
    r"`contested` was .*?(?=\s*(?:\||\[|\n|$))",
    r"`values` re-keyed .*?Copy the column name from the unit's value_cols\.",
    r"(?:UNRESOLVED hygiene|Tier arithmetic corrected|Tier corrected)\b.*?only the (?:bookkeeping|confidence claim) was wrong\.",
    r"Hygiene: .*?(?=\s*(?:\[|\||\n|$))",
    r"This shard wrote the validity record's .*?nothing else changed\.",
    r"(?:verdict|contested|concern_type) re-keyed [^.]*?(?:Finding unchanged\.|\(verdict '[^']*'\)\.)",
    r"verdict re-keyed .*?Finding unchanged\.",
    r"contains_value corrected .*?(?=\s*(?:\[|\n|$))",
    r"verification URL repaired .*?(?=\s*(?:\[|\n|$))",
    r"re-keyed verifications? with .*?(?=\s*(?:\[|\n|$))",
)]
_AUDIT_LEAD = re.compile(r"(?:(?:re-keyed|reclassed|class_out) [\w/]+ -> [\w/]+(?:\.\s*| -- )|contains_value repaired -- |proposed_refs repaired -- |"
                         r"value keys renamed to backend columns \([^)]*\)\.\s*)")

# what must never reach a reader; sweep_gates and the merges can test a note against it
MACHINE_TEXT = re.compile(r"\[QC[\] ]|surviving ref\(s\)|\[reclass |\[ORCHESTRATOR AUDIT|\[(?:SCHEMA|ENTITY) NORMALIZED|"
                          r"\[INDEPENDENCE ADJUDICATED|\[gate \w fix|\[orchestrator|\[repair \d|name_found=|\bORCHESTRATOR \d{4}-")


def _close(s, i):
    """Index just past the bracket that opens at s[i], nested brackets counted; None when it never closes."""
    depth = 0
    for j in range(i, len(s)):
        depth += (s[j] == "[") - (s[j] == "]")
        if depth == 0:
            return j + 1
    return None


def _join(a, mid, b):
    a, b = a.rstrip(" "), b.lstrip(" ")
    parts = [p for p in (a, mid, b) if p]
    out = ""
    for p in parts:
        out += p if not out or out.endswith("\n") or p.startswith("\n") else " " + p
    return out


def split_note(text):
    """(text for a person, [engine messages]). Text with no engine message comes back unchanged."""
    if not isinstance(text, str) or ("[" not in text and "ORCHESTRATOR 20" not in text):
        return text, []
    s, log = text, []

    # 1. whole brackets of bookkeeping, and brackets whose label alone goes
    pos = 0
    while (m := _DROP_BRACKET.search(s, pos)):
        end = _close(s, m.start())
        if end is None:
            pos = m.end()
            continue
        log.append(s[m.start():end])
        s = _join(s[:m.start()], "", s[end:])
        pos = max(0, m.start() - 1)
    pos = 0
    while (m := _OPEN_BRACKET.search(s, pos)):
        end = _close(s, m.start())
        if end is None:
            pos = m.end()
            continue
        log.append(s[m.start():end])
        inner = s[m.end():end - 1].strip()
        if m.groupdict().get("col"):
            inner = f"About {m['col']}: {inner}"
        s = _join(s[:m.start()], inner[:1].upper() + inner[1:], s[end:])
        pos = m.start() + len(inner)

    # 2. a bare label, then its message
    while (m := _LABEL.search(s)):
        rest, plain = s[m.end():], ""
        for p in _AUDIT:
            if (a := p.match(rest)):
                log.append(m.group(0).strip() + " " + a.group(0).strip())
                if (u := _SEARCHED.search(a.group(0))):
                    plain = f"Checked, but it does not give this value: {u['u'].rstrip('.,')}"
                rest = rest[a.end():]
                break
        else:
            lead = _AUDIT_LEAD.match(rest)
            log.append((m.group(0) + (lead.group(0) if lead else "")).strip())
            rest = rest[lead.end():] if lead else rest
            rest = rest[:1].upper() + rest[1:]
        s = _join(s[:m.start()], plain, rest)

    # 3. [QC] messages
    while (m := re.search(r"\[QC\]\s*", s)):
        rest, plain = s[m.end():], ""
        for p, sentence in _QC:
            if (a := p.match(rest)):
                log.append("[QC] " + a.group(0))
                if sentence:
                    g = a.groupdict()
                    if g.get("k"):
                        g["k"] = g["k"].lower()
                    plain = sentence.format(**g)
                rest = rest[a.end():]
                break
        else:
            log.append("[QC]")          # not a known message: the tag goes, the words stay
            rest = re.sub(r"^dropped fill: ", "", rest)
        if plain and plain in s[:m.start()]:
            plain = ""
        s = _join(s[:m.start()], plain, rest)
    if not log:
        return text, []
    if not s.strip(" |"):               # nothing but bookkeeping: say what it meant for the reader
        now = re.findall(r"\[reclass [^\]]*now (\w+)", " ".join(log))
        s = _LOAD.get(now[-1], "") if now else ""
    return s.strip(), log


def quiet_period(rule):
    """`staleness_rule` in words; "" when no quiet period applies. trackers/pipelines/web/ext.js says the same."""
    rule = str(rule or "").strip()
    m = re.match(r"(\d)\s*y\w*\s*->\s*(shelved|cancelled)", rule)
    if m:
        n = {"2": "two", "4": "four"}.get(m[1], m[1])
        return f"No news for {n} years, so treated as {m[2]}."
    # "none", "n/a -- operating line", "no_change": no quiet period was applied, so there is nothing to say
    return "" if " " not in rule or re.match(r"(?i)(none|no|n/?a|not applicable|not met|not a dormancy case)\b", rule) else rule


def clean_record(r):
    """Move engine messages on one record into `qc_log`, in place. Returns how many moved."""
    n = 0
    for k in NOTE_FIELDS:
        s, log = split_note(r.get(k))
        if log:
            r[k] = s
            r["qc_log"] = (r["qc_log"] if isinstance(r.get("qc_log"), list) else []) + log
            n += len(log)
    return n


def clean_store(o):
    """Every record in a staged document, at any depth, in place. Returns how many messages moved."""
    if isinstance(o, dict):
        return clean_record(o) + sum(clean_store(v) for k, v in o.items() if k != "qc_log")
    if isinstance(o, list):
        return sum(clean_store(v) for v in o)
    return 0


def _dump_like(raw, before, after):
    """`after` in the format `raw` was written in, or None when no format reproduces it."""
    for ind in (1, 2, None, 0):
        for ea in (False, True):
            for nl in ("", "\n"):
                if json.dumps(before, indent=ind, ensure_ascii=ea) + nl == raw:
                    return json.dumps(after, indent=ind, ensure_ascii=ea) + nl
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--glob", default="batches/*/staging/**/staged_*.json")
    a = ap.parse_args()
    files = total = 0
    odd = []
    for f in sorted(glob.glob(a.glob, recursive=True)):
        raw = open(f, encoding="utf-8").read()
        if not MACHINE_TEXT.search(raw) and "[" not in raw:
            continue
        doc = json.loads(raw)
        n = clean_store(doc)
        if not n:
            continue
        out = _dump_like(raw, json.loads(raw), doc)
        if out is None:
            odd.append(f)
            out = min((json.dumps(doc, indent=i, ensure_ascii=e) + ("\n" if raw.endswith("\n") else "")
                       for i in (1, 2) for e in (False, True)),
                      key=lambda o: len(set(o.split("\n")) - set(raw.split("\n"))))
        files, total = files + 1, total + n
        if a.apply:
            open(f, "w", encoding="utf-8").write(out)
    print(f"{total} engine message(s) in {files} file(s) {'moved to qc_log' if a.apply else 'to move (dry run)'}")
    for f in odd:
        print(f"  mixed formatting, rewritten in the nearest one: {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
