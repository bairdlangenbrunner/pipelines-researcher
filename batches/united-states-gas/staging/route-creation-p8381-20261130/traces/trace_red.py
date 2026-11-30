"""Trace the red 'Silver Spur Centerline' on FERC Figure 1-1 (Project Overview Map), as reproduced by Oil & Gas Watch.
Pixels only; lon/lat come from georef.py.

Mask: red (r>200, g<60, b<60) above the legend (rows < 680). The line runs north to south, so each row's red
pixels are averaged to one x; rows with no red (where the Jackpot station marker sits on the line) are skipped
and the line passes straight through. The row centers are then thinned to one point every 4 rows, keeping the
first and last rows, which are the ends of the drawn line at the Northwest Pipeline and the Ruby Pipeline.
Usage: python -I trace_red.py <map.png> <trace.json>"""
import json, sys
import numpy as np
from PIL import Image

img, out = sys.argv[1], sys.argv[2]
a = np.array(Image.open(img).convert("RGB")).astype(int)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
m = (r > 200) & (g < 60) & (b < 60)
m[680:] = False
rows = [(float(np.nonzero(m[y])[0].mean()), float(y)) for y in range(m.shape[0]) if m[y].any()]
keep = [p for i, p in enumerate(rows) if i % 4 == 0 or i == len(rows) - 1]
line = [[round(x, 1), y] for x, y in keep]
json.dump({"image": "maps/silver_spur_ferc_map_ogw.png", "polylines": [line],
           "notes": "Row-by-row center of the red Silver Spur Centerline, every 4th row plus the last, from its north end on the Northwest Pipeline (Delivery Regulator Station) to its south end on the Ruby Pipeline (Receipt Meter Station)."},
          open(out, "w"), indent=1)
print(len(line), "points; first", line[0], "last", line[-1])
