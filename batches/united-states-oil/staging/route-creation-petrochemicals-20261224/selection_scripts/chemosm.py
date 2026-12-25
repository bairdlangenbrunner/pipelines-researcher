from trn import *
new=[feat({"osm_way":e["id"],**e.get("tags",{})},[[q["lon"],q["lat"]] for q in e["geometry"]]) for e in json.load(open("../chem/osm2.json")) if e.get("geometry") and len(e["geometry"])>1]
have={f["properties"]["osm_way"] for f in osmf}; ALL=osmf+[f for f in new if f["properties"]["osm_way"] not in have]
