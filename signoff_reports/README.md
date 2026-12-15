# A53_chip_top Verification & Signoff Report



## 1. Signoff Status Summary

| Stage | Target | Tool/Flow | Result | Log |
| :--- | :--- | :--- | :--- | :--- |
| Standalone Macro DRC | `ring_oscillator_final.gds` | KLayout (FEOL+BEOL+Offgrid+Conn) | Passed | `ro_drc_full.lyrdb` |
| Top-Level Full DRC | `A53_chip_top.gds` | KLayout (FEOL+BEOL+Offgrid+Conn) | Passed | `a53_drc_full.lyrdb` |
| Top-Level Connectivity DRC | `A53_chip_top.gds` | KLayout (`conn_drc=true`) | Passed | `a53_drc_conn.lyrdb` |
| Antenna DRC | `A53_chip_top.gds` | KLayout (`antenna.drc`) | Passed | `a53_antenna.lyrdb` |
| Standalone Macro LVS | `ring_oscillator_final` | Magic + Netgen (`142/142` devs, `98/98` nets) | Passed | `ro_lvs_final.log` |
| Top-Level Chip LVS | `A53_chip_top` | Magic + Netgen (`54/54` insts, `48/48` nets) | Passed | `a53_top_lvs.log` |
| Analog Nominal PEX | `ring_oscillator_final` | Magic R+C PEX + NGSpice 46 (`1000 ns`, `TT, 3.3 V, 27 C`) | Passed | `pex_pre_vs_post_comparison.csv` |
| Analog PVT & Bias Sweep | `ring_oscillator_final` | Magic R+C PEX + NGSpice 46 (`500 ns`, 5 corners + 4 bias pts) | Passed | `pex_pvt_bias_summary.csv` |

---

## 2. Post-Layout Analog Verification (Pre-PEX vs Post-PEX)

### Methodology
1. **Extraction (`scripts/extract_pex.tcl`):** Magic extracted MOSFET diffusion parasitics (`ad/as/pd/ps`), interconnect resistance (`rthresh 10` ohm), and coupling/substrate capacitance (`cthresh 0.01` fF) from `gds/ring_oscillator_analog/ring_oscillator_final.gds` into `pex/ring_oscillator_final_pex.spice`.
2. **Boundary Node Identification (`scripts/run_pre_post_pex.py`):** Because the four current-starved oscillators use `03v3` MOSFETs and the XOR tree uses `05v0` standard cells, the script traces the four `03v3`-to-`05v0` boundary nets (`osc3`, `osc5`, `osc7`, `osc9`) automatically in the flattened PEX netlist.
3. **Transient Setup:** NGSpice 46 with GF180MCU `sm141064` models, `2 ns` `VDD` power-on ramp, `50 fF` load on `VO`, `1000 ns` nominal transient (`50 ns` startup discarded, `950 ns` steady-state measurement window).

### Nominal Comparison (`TT, 3.3 V, 27 C, VinVCO = 1.65 V`)
- Average Supply Current: Pre-PEX = `1267.31 uA` (`4.182 mW`) | Post-PEX = `1204.54 uA` (`3.975 mW`) | Post-PEX Peak = `1.35 mA`

| Signal | Pre-PEX Freq (MHz) | Post-PEX Freq (MHz) | Shift (%) | Pre-PEX J_rms (ps) | Post-PEX J_rms (ps) | Post-PEX J_c2c (ps) | Duty Pre / Post (%) | Rise / Fall Post-PEX (ps) | Swing Post-PEX (V) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `OSC3` | 227.48 | 172.58 | -24.1% | 7.55 | 17.59 | 31.72 | 49.9% / 49.4% | 1936 / 1714 | 0.05 to 3.10 |
| `OSC5` | 123.70 | 95.41 | -22.9% | 19.83 | 34.63 | 40.85 | 49.0% / 48.7% | 3122 / 2100 | -0.10 to 3.42 |
| `OSC7` | 87.94 | 68.33 | -22.3% | 7.02 | 66.89 | 85.63 | 49.4% / 49.0% | 3340 / 2291 | -0.12 to 3.46 |
| `OSC9` | 68.52 | 53.96 | -21.2% | 14.02 | 77.76 | 111.68 | 49.4% / 49.1% | 3387 / 2288 | -0.12 to 3.46 |
| `VO` | 159.92 | 125.90 | -21.3% | 4006.90 | 4644.37 | 6610.09 | 37.2% / 40.1% | 8388 / 2880 | -0.01 to 3.32 |

![Post-PEX Waveforms](plots/pex_all_oscillators_waveforms.png)
![Pre vs Post PEX Overlay](plots/pre_vs_post_pex_overlay.png)
![Pre vs Post PEX Metrics](plots/pre_vs_post_pex_metrics.png)
![Post-PEX Period Histograms](plots/pex_jitter_histograms.png)

---

## 3. PVT Corner & `VinVCO` Bias Sweep (`500 ns` per run)

| Run | Model | VDD (V) | Temp (C) | VinVCO (V) | OSC3 (MHz) | OSC5 (MHz) | OSC7 (MHz) | OSC9 (MHz) | VO (MHz) | VO Swing (V) | I_VDD avg (uA) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `TT_Nom` | `typical` | 3.3 | 27 | 1.65 | 172.56 | 95.40 | 68.34 | 53.96 | 119.14 | -0.01 to 3.32 | 1204.88 |
| `FF_Fast` | `ff` | 3.6 | -40 | 1.65 | 248.45 | 137.05 | 98.31 | 78.04 | 200.91 | -0.01 to 3.61 | 1916.37 |
| `SS_Slow` | `ss` | 3.0 | 125 | 1.65 | 112.62 | 62.80 | 44.94 | 35.34 | 78.01 | -0.03 to 3.02 | 735.18 |
| `FS_Cold` | `fs` | 3.3 | -40 | 1.65 | 235.44 | 129.95 | 93.02 | 73.60 | 139.21 | -0.02 to 3.30 | 1619.46 |
| `SF_Hot` | `sf` | 3.3 | 125 | 1.65 | 121.03 | 66.99 | 47.97 | 37.77 | 96.92 | -0.01 to 3.32 | 881.32 |
| `Bias_1.20V` | `typical` | 3.3 | 27 | 1.2 | 65.57 | 36.97 | 26.65 | 21.06 | 88.26 | -0.02 to 3.32 | 477.79 |
| `Bias_1.50V` | `typical` | 3.3 | 27 | 1.5 | 139.20 | 76.90 | 55.16 | 43.60 | 114.73 | -0.02 to 3.32 | 950.74 |
| `Bias_1.80V` | `typical` | 3.3 | 27 | 1.8 | 199.95 | 110.67 | 79.16 | 62.41 | 136.75 | -0.01 to 3.31 | 1449.24 |
| `Bias_2.10V` | `typical` | 3.3 | 27 | 2.1 | 225.81 | 125.17 | 89.33 | 70.22 | 128.98 | -0.01 to 3.31 | 1737.34 |

![PVT and Bias Summary](plots/pex_pvt_bias_summary.png)


---

