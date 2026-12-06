"""
fix_nw2a.py - Bridge sub-0.6um same-potential VDD N-well gaps (GF180MCU NW.2a_LV)

Usage (from repo root):
    klayout -b -r scripts/fix_nw2a.py

What it does:
  1. Reads gds/ring_oscillator_analog/ring_oscillator_final.gds
  2. Uses morphological closing (+0.305um / -0.305um) on Nwell (21/0) to fill
     ONLY interior gaps <= 0.61um without expanding outer N-well boundaries.
  3. Safety check: aborts without writing if any bridge overlaps COMP (22/0)
     or Poly2 (30/0).
  4. Writes the cleaned macro back in place and reports before/after NW.2a_LV counts.
"""

import os
import sys
import pya

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GDS_PATH = os.path.join(
    REPO_ROOT, "gds", "ring_oscillator_analog", "ring_oscillator_final.gds"
)

MIN_SPACE_UM = 0.60   # GF180MCU NW.2a_LV same-potential N-well spacing
BRIDGE_HALF_UM = 0.305

ly = pya.Layout()
ly.read(GDS_PATH)
top = ly.top_cell()
dbu = ly.dbu

l_nw = ly.layer(21, 0)    # Nwell
l_comp = ly.layer(22, 0)  # COMP
l_poly = ly.layer(30, 0)  # Poly2

r_nw = pya.Region(top.begin_shapes_rec(l_nw))
r_comp = pya.Region(top.begin_shapes_rec(l_comp))
r_poly = pya.Region(top.begin_shapes_rec(l_poly))

min_space_dbu = int(round(MIN_SPACE_UM / dbu))
before_cnt = r_nw.space_check(min_space_dbu).count()
print(f"Target GDS: {GDS_PATH}")
print(f"NW.2a_LV (< {MIN_SPACE_UM}um) before: {before_cnt}")

d = int(round(BRIDGE_HALF_UM / dbu))
bridges = r_nw.sized(d).sized(-d) - r_nw
comp_hits = (bridges & r_comp).count()
poly_hits = (bridges & r_poly).count()
print(f"Bridges: {bridges.count()} | COMP overlaps: {comp_hits} | Poly overlaps: {poly_hits}")

if comp_hits != 0 or poly_hits != 0:
    print("ABORTED: Bridges touch COMP or Poly. No files modified.")
    sys.exit(1)

top.shapes(l_nw).insert(bridges)

r_nw_after = pya.Region(top.begin_shapes_rec(l_nw))
after_cnt = r_nw_after.space_check(min_space_dbu).count()
print(f"NW.2a_LV (< {MIN_SPACE_UM}um) after:  {after_cnt}")

ly.write(GDS_PATH)
print("SUCCESS: Updated macro GDS written.")
