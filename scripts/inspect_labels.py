import pya

ly = pya.Layout()
ly.read("gds/ring_oscillator_analog/ring_oscillator_final.gds")
top = ly.top_cell()

for li in ly.layer_indexes():
    info = ly.get_info(li)
    texts = [s.text.string for s in top.shapes(li).each() if s.is_text()]
    if texts:
        print(f"Layer {info.layer}/{info.datatype} ({len(texts)} labels): {sorted(set(texts))}")
