import pya

ly = pya.Layout()
ly.read("ring_oscillator_final.gds")
top = ly.top_cell()
dbu = ly.dbu

l_comp  = ly.layer(22, 0)
l_nwell = ly.layer(21, 0)
l_poly  = ly.layer(30, 0)
l_pplus = ly.layer(31, 0)
l_nplus = ly.layer(32, 0)
l_cont  = ly.layer(33, 0)

r_comp  = pya.Region(top.begin_shapes_rec(l_comp))
r_nwell = pya.Region(top.begin_shapes_rec(l_nwell))
r_poly  = pya.Region(top.begin_shapes_rec(l_poly))
r_pplus = pya.Region(top.begin_shapes_rec(l_pplus))
r_nplus = pya.Region(top.begin_shapes_rec(l_nplus))
r_cont  = pya.Region(top.begin_shapes_rec(l_cont))

# Separate N-tap geometry inside Nwell from actual transistors
ntap_comp  = r_comp & r_nwell & r_nplus
other_comp = r_comp - ntap_comp
ntap_cont  = r_cont & ntap_comp
other_cont = r_cont - ntap_cont

# Cut N-tap COMP away from PMOS Poly2 (0.52um) and Pplus (0.18um), then drop thin slivers
pmos_poly = r_poly & r_nwell
cut_comp  = pmos_poly.sized(int(round(0.52 / dbu))) | r_pplus.sized(int(round(0.18 / dbu)))
ntap_comp_new = (ntap_comp - cut_comp).sized(int(round(-0.12 / dbu))).sized(int(round(0.12 / dbu)))

# Keep only whole N-tap contacts that stay properly enclosed by the remaining N-tap COMP
ntap_cont_new = ntap_cont.inside(ntap_comp_new.sized(int(round(-0.08 / dbu))))

# Rebuild Nplus inside Nwell cleanly around the remaining N-tap COMP (0.18um enclosure)
# Keep only NMOS Nplus (never touching Nwell) so no N-tap overhang slivers remain
# Keep all real NMOS Nplus (including XORs touching Nwell) and drop only < 0.40um overhang slivers
nplus_outside_nw = (r_nplus - r_nwell).sized(int(round(-0.20 / dbu))).sized(int(round(0.20 / dbu)))
# 0.16um enclosure satisfies GF180MCU N-tap enclosure without colliding with Pplus/PCOMP
nplus_in_nw_new  = ntap_comp_new.sized(int(round(0.16 / dbu)))



top.shapes(l_comp).clear()
top.shapes(l_comp).insert(other_comp | ntap_comp_new)

top.shapes(l_cont).clear()
top.shapes(l_cont).insert(other_cont | ntap_cont_new)

top.shapes(l_nplus).clear()
top.shapes(l_nplus).insert(nplus_outside_nw | nplus_in_nw_new)

ly.write("ring_oscillator_final_fixed.gds")
print("Done: wrote ring_oscillator_final_fixed.gds")
