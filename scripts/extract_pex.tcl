# scripts/extract_pex.tcl
# Run with: magic -dnull -noconsole -rcfile $PDK_ROOT/gf180mcuD/libs.tech/magic/gf180mcuD.magicrc scripts/extract_pex.tcl

gds read gds/ring_oscillator_analog/ring_oscillator_final.gds
load ring_oscillator_final
select top cell
port makeall

# Full R+C parasitic extraction
extract do local
extract all
ext2sim labels on
ext2sim
extresist tolerance 10
extresist

ext2spice lvs
ext2spice cthresh 0.01
ext2spice rthresh 10
ext2spice extresist on
ext2spice -o pex/ring_oscillator_final_pex.spice
quit -noprompt
