"""Stage route candidates for the eight Buckeye new rows (discovery-buckeye-20261218).

    python batches/united-states-oil/staging/route-creation-buckeye-20261219/build_routes.py

The rows are not on the sheet yet, so they have no ProjectID. Each candidate is keyed to its
new-row card (`project_id = "new:<slug>"`) and its file is `candidate_routes/new-<slug>.geojson`.
When a row is appended, rename the file to `<ProjectID>.geojson` and set the record's project_id
before any routes-repo step.

Geometry is copied from Buckeye's public asset map service (layer 2), saved 2026-12-18 in the
discovery batch's `source_geometry/`. No coordinate is typed or moved here. The script only
selects which of the map's lines go to which row. Never writes the sheet or the routes repo.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import build_route_candidate as brc  # noqa: E402
import route_provenance  # noqa: E402
import validate_route_candidate as gate  # noqa: E402
from adapter_base import geodesic_km, geom_endpoints  # noqa: E402
from pyproj import Geod  # noqa: E402

DISCOVERY = ROOT / "batches/united-states-oil/staging/discovery-buckeye-20261218"
SRC = DISCOVERY / "source_geometry"
MAP_PAGE = "https://www.buckeye.com/what-we-do/asset-map"
LAYER_QUERY = ("https://gis.buckeye.com/hosting/rest/services/Hosted/PublicWebsiteData_PublicView/"
               "FeatureServer/2/query?where=1%3D1&outFields=*&outSR=4326&f=geojson")
SOURCE_NAME = "Buckeye Partners public asset map, pipelines layer"
MI_KM = 1.609344
GEOD = Geod(ellps="WGS84")

# slug -> the saved map segments the row takes whole
WHOLE = {
    "connecticut-massachusetts": ["connecticut-massachusetts"],
    "iowa": ["iowa"],
    "maine": ["maine"],
    "midwest": ["midwest"],
    "west-shore": ["west-shore"],
    "wood-river": ["wood-river"],
}

GENERAL = ("The route is copied from the pipelines layer of Buckeye's public asset map, saved on December 18, 2026. "
           "Buckeye draws the map with few points, so the line shows the corridor and not the exact pipe position. "
           "Accuracy is medium for that reason.")


def parts_of(segment):
    g = json.loads((SRC / f"segment_{segment}.geojson").read_text())["features"][0]["geometry"]
    return g["coordinates"] if g["type"] == "MultiLineString" else [g["coordinates"]]


def km(part):
    lons, lats = [p[0] for p in part], [p[1] for p in part]
    return GEOD.line_length(lons, lats) / 1000.0


def split_northeast():
    """The map draws Buckeye Pipe Line Company's Linden system (row a) and Buckeye Pipe Line Transportation's
    Paulsboro system (row b) as one network. Tariffs: a = Linden to Macungie, Utica, Rochester, Buffalo and the
    New York airports; b = Paulsboro and Malvern to Allentown, Binghamton/Vestal, Syracuse/Van Buren, Rochester,
    Buffalo. So both run Macungie to Buffalo, where the map draws two lines on some stretches and one on others."""
    a, b, log = [], [], defaultdict(float)
    shared = defaultdict(list)
    for p in parts_of("northeast"):
        lons, lats = [c[0] for c in p], [c[1] for c in p]
        if min(lats) < 40.3:                                         # Paulsboro, Malvern, Malvern to Macungie
            b.append(p); log["b only: Paulsboro and Malvern lines"] += km(p)
        elif max(lons) > -75.5 and max(lats) < 41.0:                 # New Jersey, New York City, Linden to Macungie, Fullerton
            a.append(p); log["a only: Linden lines, airports, Fullerton"] += km(p)
        elif min(lons) < -75.9 and max(lats) < 40.6:                 # Macungie west to Sinking Spring
            a.append(p); log["a only: Macungie to Sinking Spring"] += km(p)
        elif min(lats) > 43.0 and max(lons) > -75.5:                 # Syracuse east to Utica
            a.append(p); log["a only: Syracuse to Utica"] += km(p)
        else:
            ends = tuple(sorted([(round(p[0][0], 3), round(p[0][1], 3)), (round(p[-1][0], 3), round(p[-1][1], 3))]))
            shared[ends].append(p)
    # Macungie North: two different lines leave north (one direct, one through the Fullerton junction).
    JCT = (-75.570, 40.621)
    for ends, ps in shared.items():
        touches_jct = any(abs(e[0] - JCT[0]) < 0.002 and abs(e[1] - JCT[1]) < 0.002 for e in ends)
        if len(ps) >= 2:                                             # drawn twice: one line each
            a.append(ps[0]); b.append(ps[1])
            for extra in ps[2:]:
                a.append(extra); b.append(extra)
            log["drawn twice, one line to each row"] += km(ps[0])
        elif touches_jct:                                            # the line through the Fullerton junction
            a.append(ps[0]); log["a: Macungie North to Dupont through the Fullerton junction"] += km(ps[0])
        elif abs(ends[0][0] - -75.654) < 0.01 and abs(ends[1][0] - -75.578) < 0.01 or \
                abs(ends[1][0] - -75.654) < 0.01 and abs(ends[0][0] - -75.578) < 0.01:
            b.append(ps[0]); log["b: Macungie North to Dupont, the direct line"] += km(ps[0])
        else:                                                        # drawn once where both systems run
            a.append(ps[0]); b.append(ps[0]); log["drawn once, given to both rows"] += km(ps[0])
    a += parts_of("pittsburgh")
    log["a only: Pittsburgh lines"] = sum(km(p) for p in parts_of("pittsburgh"))
    return a, b, {k: round(v, 1) for k, v in log.items()}


NE_A = (" Buckeye's map draws this row's lines and the Paulsboro row's lines as one network and does not say which line "
        "belongs to which company. This row takes the Linden, New York City, airport, Fullerton, Sinking Spring, Utica "
        "and Pittsburgh lines, following Buckeye Pipe Line Company's tariff. Between Macungie and Buffalo both companies "
        "run. Where the map draws two lines there, each row takes one. Where it draws one line, both rows take it. "
        "Which of two side by side lines is this company's is not known.")
NE_B = (" Buckeye's map draws this row's lines and the Linden row's lines as one network and does not say which line "
        "belongs to which company. This row takes the Paulsboro and Malvern lines and the line from Malvern to Macungie, "
        "following Buckeye Pipe Line Transportation's tariff. Between Macungie and Buffalo both companies run. Where the "
        "map draws two lines there, each row takes one. Where it draws one line, both rows take it. Which of two side by "
        "side lines is this company's is not known. The map does not draw the segment from Malvern toward Harrisburg.")
EXTRA = {
    "midwest": " The map line covers Ohio, Michigan and Indiana. The staged length of 1,800 miles also counts lines the map does not draw.",
    "iowa": " The map line measures less than the 650 miles Buckeye's annual report gives.",
    "west-shore": " The map line measures less than the staged length.",
}


def main():
    cands = {c["slug"]: c for c in json.loads((DISCOVERY / "staged_new.json").read_text())["candidates"]}
    ne_a, ne_b, ne_log = split_northeast()
    geoms = {slug: [p for s in segs for p in parts_of(s)] for slug, segs in WHOLE.items()}
    geoms["northeast-a"], geoms["northeast-b"] = ne_a, ne_b
    notes = {slug: GENERAL + EXTRA.get(slug, "") for slug in geoms}
    notes["northeast-a"] = GENERAL + NE_A
    notes["northeast-b"] = GENERAL + NE_B

    (HERE / "candidate_routes").mkdir(exist_ok=True)
    (HERE / "source_geometry").mkdir(exist_ok=True)
    (HERE / "source_geometry" / "northeast_split.json").write_text(json.dumps(
        {"rule": split_northeast.__doc__, "km_by_rule": ne_log}, indent=1))
    meta = {"mode": "route-creation", "commodity": "oil",
            "scope": {"country": "United States", "commodity": "oil"}}
    from route_integrity import load_boundaries, BOUNDARIES
    boundaries = load_boundaries() if BOUNDARIES.exists() else None
    units, out = [], []
    for slug in sorted(geoms):
        c = cands[slug]
        v = c["values"]
        pid = f"new:{slug}"
        unit_mi = (v.get("LengthKnownUnits") or "").strip()
        sheet_km = round(float(v["LengthKnown"]) * MI_KM, 1) if v.get("LengthKnown") and unit_mi == "mi" else None
        wl = {"project_id": pid, "sheet_rows": [], "pipeline_name": v["PipelineName"],
              "segment_names": [v["SegmentName"]] if v.get("SegmentName") else [], "commodity": "oil",
              "countries": ["united states"], "sheet_length_km": sheet_km, "current_route_accuracy": "no route",
              "current_route_notes": "", "current_route_creator": "", "current_route_ref": "",
              "existing_route": {"present": False, "geodesic_km": None}, "prior_suggestions": [],
              "gulfpub_hits": [], "facility_anchors": []}
        units.append(wl)
        geom = brc._normalize_geom({"type": "MultiLineString", "coordinates": geoms[slug]})
        gj_rel = f"candidate_routes/new-{slug}.geojson"
        gj_path = HERE / gj_rel
        gj_path.write_text(json.dumps({"type": "FeatureCollection", "features": [
            {"type": "Feature", "properties": {"ProjectID": pid, "PipelineName": v["PipelineName"],
                                               "SegmentName": v.get("SegmentName", ""), "source": SOURCE_NAME,
                                               "source_url": LAYER_QUERY, "source_saved": "2026-12-18"},
             "geometry": geom}]}, indent=1))
        ep = geom_endpoints(geom)
        endpoints = {"start": {"name": "", "lon": ep[0][0] if ep[0] else None, "lat": ep[0][1] if ep[0] else None},
                     "end": {"name": "", "lon": ep[1][0] if ep[1] else None, "lat": ep[1][1] if ep[1] else None}}
        qc = gate.validate_candidate(gj_path, project_id=pid, commodity="oil", sheet_km=sheet_km,
                                     allowed_countries={"united states"}, method="gis_vector",
                                     replacement=False, boundaries=boundaries)
        # The file cannot carry a ProjectID name yet: the row is not on the sheet. That one format error is expected.
        name_errs = [e for e in qc["errors"] if "[format] filename" in e]
        qc["errors"] = [e for e in qc["errors"] if e not in name_errs]
        qc["warnings"] += ["[format] the file is named for the new row, not a ProjectID: the row has no ProjectID until it is appended"] * bool(name_errs)
        qc["passed"] = not qc["errors"]
        note = notes[slug]
        for e in qc["errors"]:
            if "[integrity] length" in e:
                note += (f" The map line measures about {geodesic_km(geom) / MI_KM:,.0f} miles against the staged "
                         f"{float(v['LengthKnown']):,.0f} miles. That is outside the allowed range, so the length check did not pass.")
            else:
                note += " A check did not pass: " + e + "."
        source = {"name": SOURCE_NAME, "url": LAYER_QUERY, "license": "", "odbl": False,
                  "fetched_utc": "2026-12-18T15:43:00Z"}
        rec = brc._route_record(pid, "oil", "gis", geom, gj_rel, source, None, False, {}, qc, endpoints,
                                note, "", "", wl, "", suggested_accuracy="medium")
        rec["proposed_sheet"] = {"RouteCreator": "CB", "RouteNotes": "CB: route from GIS source",
                                 "Route [ref]": f"{MAP_PAGE}; {LAYER_QUERY}"}
        rec["proposed_refs"] = [MAP_PAGE, LAYER_QUERY]
        rec["qc"] = qc
        rec["provenance"] = route_provenance.summary(rec)
        cand = {"project_id": pid, "commodity": "oil", "sheet_rows": [], "pipeline_name": v["PipelineName"],
                "segment_names": wl["segment_names"], "countries": ["united states"], "method": "gis_vector",
                "geometry_file": gj_rel, "source": source, "georef": None, "endpoints": endpoints,
                "length_km": rec["length_km"], "sheet_length_km": sheet_km, "length_ratio": rec["length_ratio"],
                "current_route_accuracy": "no route", "suggested_route_accuracy": "medium", "replacement": False,
                "geometry_signals": {}, "qc": qc, "packet": "", "facility_anchors": [],
                "proposed_refs": rec["proposed_refs"], "proposed_sheet": rec["proposed_sheet"],
                "verifications": [], "tier": "", "researcher_notes": note}
        brc._upsert(HERE / "candidates.json", pid, cand, "candidates", meta)
        brc._upsert(HERE / "staged_resolutions.json", pid, rec, "resolutions", meta)
        out.append((slug, rec["length_km"], sheet_km, rec["length_ratio"], qc["passed"], qc["errors"]))
    (HERE / "worklist.json").write_text(json.dumps({"meta": {**meta, "scope": {**meta["scope"], "rows": len(units),
                                                    "project_ids": 0, "csv": "GOIT_oil_ngl_snapshot_20261218.csv"}},
                                                    "units": units}, indent=1))
    for row in out:
        print("%-28s map %7.1f km  staged %s km  ratio %s  gate %s %s" % (
            row[0], row[1], row[2], row[3], "PASS" if row[4] else "FAIL", "; ".join(row[5])))
    print("northeast split (km):", json.dumps(ne_log, indent=1))


if __name__ == "__main__":
    main()
