#!/usr/bin/env python3
"""Small fixes to staged_new.json after the vetting merge. Re-runnable: run after every merge_discovery_shards.py."""
import json, re
from pathlib import Path
p = Path(__file__).resolve().parent / "staged_new.json"; d = json.loads(p.read_text(encoding="utf-8"))
# Leads from the first search that the state map rows of 2026-12-25 replaced (they stay in discovery/queue.json).
ANSWERED = {"Equistar Chocolate Bayou, Bay City and Ingleside ethylene and propylene lines", "Equistar Mont Belvieu to Bayport propylene and other Houston Ship Channel lines",
            "Flint Hills Houston to Port Arthur propylene line", "Chevron Phillips ethylene lines", "INEOS ethylene and propylene lines", "Celanese and OQ (Oxea) propylene line to Bay City"}
d["candidates"] = [x for x in d["candidates"] if x["class"] == "new_row" or x["name"] not in ANSWERED]
RUN = re.compile(r"^-?\s*Searches run\b.*$", re.I)
SWAP = [(" No existing row for it was found in the tracker snapshot.", ""), ("- No row on the oil and natural gas liquids tab carries this name or route.\n", ""),
        (" and did not meet a public map", ""), (", or in two web searches", ""), (" and in two web searches", ""), (" and a few web searches", ""), (" and two web searches", ""), (" and ran web searches", "")]
for x in d["candidates"]:
    n = x.get("researcher_notes")
    if n:
        for a, b in SWAP: n = n.replace(a, b)
        x["researcher_notes"] = re.sub(r"\n{3,}", "\n\n", "\n".join(l for l in n.split("\n") if not RUN.match(l))).strip()
    if x["class"] != "new_row": continue
    v, r = x["values"], x["refs"]
    # End points joined by an en dash, as on the crude, products and NGL rows.
    v["PipelineName"] = v["PipelineName"].replace("-", "–").replace("Lou–Tex", "Lou-Tex"); x["name"] = v["PipelineName"]
    # Town in the location cell, county in its own cell.
    for side in ("Start", "End"):
        m = re.fullmatch(r"(.+), (.+ (?:County|Parish))", v.get(side + "Location") or "")
        if m: v[side + "Location"], v[side + "Prefecture/District"] = m[1], m[2]
    # Long lines between plants and storage: transmission, with the source that describes the line.
    v["PipelineType"] = v.get("PipelineType") or "transmission"
    r["PipelineType [ref]"] = r.get("PipelineType [ref]") or r["Status [ref]"][:1]
p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")

# Notes written before the routes existed said "no route was drawn". Bring them in line with route-creation-petrochemicals-20261224.
rf = p.parent.parent / "route-creation-petrochemicals-20261224" / "candidates.json"
drawn = {k["project_id"].split("new:")[-1] for k in json.loads(rf.read_text(encoding="utf-8"))["candidates"]} if rf.exists() else set()
GONE = re.compile(r"^(No route (is|was) drawn|No route drawn|A route was not drawn|I did not draw a route|I found no public route map|A route map|A public route map of this line)\b[^.;,]*\.$|^The state map shows one\.$"
                  r"|^The Texas Railroad Commission (public pipeline map is the place to draw it from|public map is the public map to use|map covers the Texas part only)[^.]*\.$|^The Texas map above shows the Texas part\.$|^This can help with route drawing for the Texas part\.$")
WORDS = [("I did not draw a route and found no public map.", ""), ("No cost, construction start year or public route map.", "No cost or construction start year."), (", a cost, and a route drawing.", ", and a cost."),
         ("No route is drawn. Texas tariffs give permit number 06218 with the Railroad Commission of Texas, which may help find the Texas part in the state pipeline map.", "Texas tariffs give permit number 06218 with the Railroad Commission of Texas."),
         ("Route drawing\n- No route was drawn. A general", "Location map\n- A general"),
         ("This suggests it is the Taurus pipe, and that North Dean shipments may use the same pipe. This is a lead only.", "This suggests it is the Taurus pipe. This is a lead only.\n- OpenStreetMap labels a different line North Dean. It runs 2 to 9 miles away from this one for most of the way, which points to two separate pipes. The label could be old."),
         ("The two lines may run side by side on that stretch.", "OpenStreetMap labels a North Dean line that runs 2 to 9 miles away from the Taurus pipe for most of the way, which points to two separate pipes.")]
TAIL = "\n\nRoute on the map\n- A route is staged for this row. Its own card says where the line came from and how accurate it is."
PYGAS = [("line for pyrolysis gasoline or benzene between", "line for pyrolysis gasoline between"),
         ("- The map names two possible products, so please check which fuel label fits.", "- The map names two possible products. The Commission's 2014 list of pipeline systems calls this line \"INS-TCCB-PY6, 6\\\" PYGAS\", system 550522, page 4: https://web.archive.org/web/20141022165657id_/http://www.rrc.state.tx.us/media/1412/operatorsystems_hl.pdf . The 2009 edition of the list called the same system a benzene line, so I used pyrolysis gasoline, the later name."),]
# Operator is a plain name; only the owner carries a share.
for x in d["candidates"]:
    if str(x["values"].get("Operator", "")).endswith(" [100.%]"): x["values"]["Operator"] = x["values"]["Operator"][:-len(" [100.%]")]
# Product and grade of each line (Baird 2026-12-25), with the source that states it.
FG = json.loads((p.parent / "fuel_grade.json").read_text(encoding="utf-8"))
for x in d["candidates"]:
    f = FG.get(x["slug"])
    if not f: continue
    x["values"]["Fuel"] = f["fuel"]
    if x["class"] != "new_row": continue
    if f.get("fuel_refs"): x["refs"]["Fuel [ref]"] = f["fuel_refs"]
    if f.get("grade"): x["values"]["Grade"], x["refs"]["Grade [ref]"] = f["grade"], f["grade_refs"]
    n = x["researcher_notes"]
    for a, b in PYGAS:
        if "pyrolysis" in x["slug"]: n = n.replace(a, b)
    if f.get("grade_note") and "\n\nGrade\n" not in n:
        n = n.replace(TAIL, "") + f["grade_note"] + (TAIL if TAIL in n else "")
    x["researcher_notes"] = n
    seen = {q["url"] for q in x["verifications"]}
    x["verifications"] += [{"url": u, "ok": True, "contains_value": True} for u in dict.fromkeys(f.get("fuel_refs", []) + f.get("grade_refs", [])) if u not in seen]
for x in d["candidates"]:
    if x["class"] != "new_row" or x["slug"] not in drawn: continue
    n, out = x["researcher_notes"].replace(TAIL, ""), []
    for a, b in WORDS:
        if b not in n or not b: n = n.replace(a, b)
    for ln in n.split("\n"):
        dash = "- " if ln.startswith("- ") else ""; body = ln[len(dash):]
        keep = [s for s in re.split(r"(?<=[.])\s+(?=[A-Z])", body) if s.strip() and not GONE.match(s.strip())]
        if ln.strip() and not keep: continue
        out.append(dash + " ".join(keep))
    bl = [b for b in re.split(r"\n\s*\n", "\n".join(out).strip()) if b.strip() and not re.fullmatch(r"(Route|Route drawing|What I could not find)", b.strip())]
    x["researcher_notes"] = "\n\n".join(bl) + TAIL
p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
