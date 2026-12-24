#!/usr/bin/env python3
"""Small fixes to staged_new.json after the vetting merge, and the Heartland match staged as another name on P6472.
Re-runnable: run after every merge_discovery_shards.py."""
import csv, json
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[3]; SNAP = "GOIT_oil_ngl_snapshot_20261223.csv"
p = HERE / "staged_new.json"; d = json.loads(p.read_text(encoding="utf-8")); c = {x["slug"]: x for x in d["candidates"]}
for slug, col, val in [("allegheny-access-products-pipeline", "StartLocation", "Tiffin"), ("allegheny-access-products-pipeline", "EndLocation", "Vanport"),
                       ("inland-products-pipeline", "StartLocation", "Lima and Toledo")]:
    c[slug]["values"][col] = val
x = c["colonial-line-3-products-pipeline"]; old = "- No public route map was drawn or checked in this run."
if old in x["researcher_notes"]:
    x["researcher_notes"] = x["researcher_notes"].replace(old, "- The route drawn from OpenStreetMap measures about 487 miles. That is a measurement, not a published length, so the length cell stays blank.")
# Sun Belt Connector: Baird chose cancelled on 2026-12-23, so it moves from the monitor list to the new rows.
x = c["sun-belt-connector-products-pipeline"]; x["class"], x["monitor_reason"] = "new_row", ""
for old, new in [("I suggest status cancelled, year 2026. ONEOK has not used the word \"cancelled\", so please check that choice.",
                  "Status is cancelled, year 2026. Baird chose cancelled over shelved on December 23, 2026. ONEOK has not used the word \"cancelled\"."),
                 ("- If you read this as a pause only, the status would be shelved.\n", "")]:
    x["researcher_notes"] = x["researcher_notes"].replace(old, new)
s = "heartland-products-pipeline"; pid, name = "P6472", "Heartland Pipeline"
m = c.get(s) or next(y for y in d.get("converted_to_alias", []) if y["slug"] == s)
assert m["matched_project_id"] == pid
rows = list(csv.reader(open(ROOT / "data" / SNAP, encoding="utf-8"))); h = rows[2]; g = lambda r, k: r[h.index(k)].strip()
n, r = next((i + 1, r) for i, r in enumerate(rows) if i > 2 and g(r, "ProjectID") == pid); assert not g(r, "OtherEnglishNames")
urls = m["refs"]["OtherEnglishNames [ref]"]
note = ("I suggest adding another name to this row: Heartland Pipeline. It is a refined products section of the ONEOK North System, so the name covers part of this row and not all of it.\n\n"
        "Where the name appears\n"
        f"- Kinder Morgan Energy Partners annual report for 2006, heading \"North System\": \"The Heartland pipeline comprises one of our North System's main line sections\", from Bushton, Kansas, to Des Moines, Iowa. {urls[0]}\n"
        f"- ONEOK natural gas liquids page, ONEOK North System tab: the system includes half of the Heartland Pipeline Company. {urls[1]}\n"
        f"- Phillips 66 annual report for 2025, pipeline table, row \"Heartland\": 419 miles in total, 49 of them partly owned by Phillips 66. {urls[2]}\n\n"
        "What to check\n- The Heartland section carries refined products while the rest of the system carries natural gas liquids. If you want products lines counted separately, it could become its own row instead.\n\n"
        "What accepting does\n- It fills the other English names cell and changes nothing else. The sources stay in this note.")
rec = {"project_id": pid, "sheet_row": n, "pipeline_name": g(r, "PipelineName"), "segment_name": g(r, "SegmentName"), "wiki": g(r, "Wiki"), "ref_col": "",
       "value_cols": ["OtherEnglishNames"], "primary_value_col": "OtherEnglishNames", "values": {"OtherEnglishNames": name}, "primary_value": name, "current_ref": "",
       "class_in": "FILL", "class_out": "REFS_ADDED", "proposed_refs": urls, "verifications": [dict(v, name_found=True) for v in m["verifications"] if v["url"] in urls],
       "tier": "medium", "independent": False, "source_language": "en", "researcher_notes": note, "alias_of_match": True}
d["candidates"] = [y for y in d["candidates"] if y["slug"] != s]; d["converted_to_alias"] = [m]
cc = d["meta"].setdefault("class_counts", {}); cc.update({k: sum(y["class"] == k for y in d["candidates"]) for k in ("new_row", "monitor", "matched_existing")}); d["meta"]["n_candidates"] = len(d["candidates"])
p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8")
(HERE / "staged_resolutions.json").write_text(json.dumps({"meta": {"commodity": "oil", "mode": "update", "qualifier": "alias-fills-from-matched-existing",
    "scope": {"csv": SNAP, "country": "United States", "include_pids": [pid]}, "n_fills": 1}, "resolutions": [rec]}, indent=1, ensure_ascii=False), encoding="utf-8")
print(cc, len(rec["verifications"]))

# Notes written before the routes existed said "no route was drawn". Bring them in line with route-creation-products-20261223.
import re
RT = HERE.parent / "route-creation-products-20261223" / "candidates.json"
drawn = {k["slug"] if "slug" in k else k["project_id"].split("new:")[-1]: k for k in json.loads(RT.read_text(encoding="utf-8"))["candidates"]}
NOT_DRAWN = re.compile(r"^(no (oil )?routes? (is|was|has been )?\s*drawn( here| yet| in this run)?|i did not draw a route|i drew no route|not drawn|the route was not drawn|no route has been drawn)\s*\.$", re.I)
SPLIT = re.compile(r"(?<=[.])\s+(?=[A-Z])")
WHOLE = {"- I found no cost, no maximum operating pressure and no public route map.": "- I found no cost and no maximum operating pressure.",
         "- I did not find a public route map and did not draw a route.": None,
         "- I did not draw a route and met no public map.": None,
         "- I drew no route and saw no detailed public map.": None,
         "- No route drawn and I met no public map of this line.": None,
         "- I found no start year, maximum operating pressure, cost or public route map.": "- I found no start year, maximum operating pressure or cost.",
         "- I did not draw a route and found no public map of this line.": None,
         "- I drew no route and found no public map.": None,
         "- I did not find a public route map with usable detail, so no route is drawn.": None,
         "- I found no pressure, cost, or route map in the annual reports, the two tariffs, or web searches.": "- I found no pressure or cost in the annual reports, the two tariffs, or web searches."}
NO_MAP = re.compile(r"^(no public route map was found|i (did not (find|come across)|found no|met no) (a |any )?public (route )?map( of (the|this) line| of the route)?( by itself)?|no route map found|i did not find a public map that shows this line clearly|a public route map|no route was drawn in this run, and i saw no public map of the line)\s*\.$", re.I)
fixed = 0
for y in d["candidates"]:
    k = drawn.get(y["slug"]) or drawn.get(y["slug"].replace("-products-pipeline", ""))
    if y["class"] != "new_row" or not k: continue
    out = []
    for ln in y["researcher_notes"].split("\n"):
        if ln.strip().lower() == "search limit reached": continue
        if ln in WHOLE:
            if WHOLE[ln]: out.append(WHOLE[ln])
            continue
        bullet = "- " if ln.startswith("- ") else ""; body = ln[len(bullet):]
        keep = [s for s in SPLIT.split(body) if not (NOT_DRAWN.match(s.strip()) or NO_MAP.match(s.strip()) or s.strip() == "The new row has no route of its own yet.")]
        if body.strip() and not keep: continue
        out.append(bullet + " ".join(keep))
    # drop a heading left with nothing under it
    blocks = [b for b in re.split(r"\n\s*\n", "\n".join(out).strip()) if b.strip()]
    blocks = [b for b in blocks if not (len(b.split("\n")) == 1 and re.match(r"^(Route|Map|Length and route|What I could not find|Route and what I could not find)$", b.strip()))]
    new = "\n\n".join(blocks)
    tail = "\n\nRoute\n- A route is staged for this row. Its own card says where the line came from and how accurate it is."
    if tail.strip() not in new: new += tail
    if new != y["researcher_notes"]: y["researcher_notes"] = new; fixed += 1
p.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8"); print("notes brought in line with the routes:", fixed)
