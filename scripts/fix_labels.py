"""
fix_labels.py - Strip flattened subcell text labels from ring_oscillator_final.gds,
keeping only the 4 true top-level port labels: VDD, GND, VinVCO, VO.
"""
import os
import pya

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GDS_PATH = os.path.join(
    REPO_ROOT, "gds", "ring_oscillator_analog", "ring_oscillator_final.gds"
)
KEEP = {"VDD", "GND", "VinVCO", "VO"}

ly = pya.Layout()
ly.read(GDS_PATH)
top = ly.top_cell()

removed = 0
kept = []

for li in ly.layer_indexes():
    shapes = top.shapes(li)
    to_delete = []
    for s in shapes.each():
        if s.is_text():
            if s.text.string in KEEP:
                kept.append((ly.get_info(li).layer, s.text.string))
            else:
                to_delete.append(s)
    for s in to_delete:
        shapes.erase(s)
        removed += 1

print(f"Removed {removed} internal subcell labels.")
print(f"Kept {len(kept)} top-level port labels: {sorted(set(kept))}")

ly.write(GDS_PATH)
print(f"SUCCESS: Cleaned labels written to {GDS_PATH}")
