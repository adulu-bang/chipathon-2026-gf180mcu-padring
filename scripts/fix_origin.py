"""
fix_origin.py - Normalize ring_oscillator_final.gds so its lower-left bounding box
is at (0, 0), matching the LEF ORIGIN offset expected by A53_chip_top.gds.
"""
import os
import pya

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GDS_PATH = os.path.join(
    REPO_ROOT, "gds", "ring_oscillator_analog", "ring_oscillator_final.gds"
)

ly = pya.Layout()
ly.read(GDS_PATH)
top = ly.top_cell()
b = top.bbox()

if b.left == 0 and b.bottom == 0:
    print("Already normalized to (0, 0). Nothing to do.")
else:
    dx, dy = -b.left, -b.bottom
    top.transform(pya.Trans(dx, dy))
    nb = top.bbox()
    print(f"Shifted by ({dx*ly.dbu:.3f}, {dy*ly.dbu:.3f}) um")
    print(f"New bbox: ({nb.left*ly.dbu:.3f}, {nb.bottom*ly.dbu:.3f}) to ({nb.right*ly.dbu:.3f}, {nb.top*ly.dbu:.3f}) um")
    ly.write(GDS_PATH)
    print(f"SUCCESS: Normalized GDS written to {GDS_PATH}")
