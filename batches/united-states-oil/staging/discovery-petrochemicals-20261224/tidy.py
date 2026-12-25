#!/usr/bin/env python3
"""Small fixes to staged_new.json after the vetting merge. Re-runnable: run after every merge_discovery_shards.py."""
import json, re
from pathlib import Path
p = Path(__file__).resolve().parent / "staged_new.json"; d = json.loads(p.read_text(encoding="utf-8"))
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
