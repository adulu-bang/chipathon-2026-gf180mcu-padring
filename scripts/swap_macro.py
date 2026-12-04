import pya

ly_top = pya.Layout()
ly_top.read("A53_chip_top.gds")

ly_ro = pya.Layout()
ly_ro.read("ring_oscillator_analog/ring_oscillator_final.gds")

target = ly_top.cell("ring_oscillator_final")
target.clear()
target.copy_tree(ly_ro.top_cell())

ly_top.write("A53_chip_top_fixed.gds")
print("Done: wrote A53_chip_top_fixed.gds")
