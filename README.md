# Ring Oscillator Based True Random Number Generator With Built-In Self Test

## 1. Project Information
* **Track:** A
* **Team:** A53: IRIS Labs Hardware
* **Lead:** @adulu-bang (NITK, Surathkal - Senior Undergrad)
* **Members:** @Adithya1435, @shamithoysal, @ChetanSK7, @PDK34, @krishmehta5760-design, @Vishva2006chavada (NITK, Surathkal)
* **PDK:** GlobalFoundries GF180mcuD
* **Project Tracker:** [Tracker Sheet](https://docs.google.com/spreadsheets/d/1-ozuuI4A2vr-vA2QuO2DlhXjDHzm8IHm-ncEqCDuqfo/edit?gid=0#gid=0)

---

## 2. Signoff Status

Verification methodology, Pre-PEX, Post-PEX tables, PVT/bias sweeps, and waveforms are documented in [**`signoff_reports/README.md`**](signoff_reports/README.md).

| Verification Stage | Scope | Tool/Flow | Status | Log |
| :--- | :--- | :--- | :--- | :--- |
| **Standalone Macro DRC** | `ring_oscillator_final.gds` | KLayout (FEOL+BEOL+Offgrid+Conn) | **Passed** | [`signoff_reports/ro_drc_full.lyrdb`](signoff_reports/ro_drc_full.lyrdb) |
| **Top-Level Full DRC** | `A53_chip_top.gds` | KLayout (FEOL+BEOL+Offgrid+Conn) | **Passed** | [`signoff_reports/a53_drc_full.lyrdb`](signoff_reports/a53_drc_full.lyrdb) |
| **Slot Connectivity DRC** | `A53_chip_top.gds` | KLayout (`conn_drc=true`) | **Passed** | [`signoff_reports/a53_drc_conn.lyrdb`](signoff_reports/a53_drc_conn.lyrdb) |
| **Antenna DRC** | `A53_chip_top.gds` | KLayout (`antenna.drc`) | **Passed** | [`signoff_reports/a53_antenna.lyrdb`](signoff_reports/a53_antenna.lyrdb) |
| **Analog Macro LVS** | `ring_oscillator_final` | Magic + Netgen (`142/142` devs, `98/98` nets) | **Passed** | [`signoff_reports/ro_lvs_final.log`](signoff_reports/ro_lvs_final.log) |
| **Top-Level Integration LVS** | `A53_chip_top` | Magic + Netgen (`54/54` insts, `48/48` nets) | **Passed** | [`signoff_reports/a53_top_lvs.log`](signoff_reports/a53_top_lvs.log) |
| **Analog PEX & PVT Corners** | `ring_oscillator_final` | Magic R+C PEX + NGSpice (`1 us` nom, `500 ns` PVT/Bias) | **Passed (`VO`: `125.90 MHz` TT, `78.01 MHz` SS, `200.91 MHz` FF; max `I_VDD` `1.92 mA`)** | [`signoff_reports/README.md`](signoff_reports/README.md) |
| **Mixed-Signal Co-Sim** | PEX Analog + Digital RTL | NGSpice `vlnggen` + Verilator | **Planned** |  |

---

## 3. Design Objectives & System Overview
Implement a secure mixed-signal True Random Number Generator (TRNG) on GF180MCU using thermal noise-induced phase jitter, coupled with real-time NIST-compliant health monitoring and a self-timed UART readout.

* **Supply Voltage:** 3.3 V
* **Target Throughput:** ~2.5 Mbps (Whitened)
* **Entropy Source:** Quad Current-Starved Ring Oscillators (3, 5, 7, and 9 stages) combined via an XOR tree.
* **Health Monitoring:** NIST SP 800-90B compliant BIST engine evaluating Repetition Count (RCT) and Adaptive Proportion (APT) in real time.
* **Interface:** Parameterizable UART TX with `valid` / `busy` flow control and external test mode injection.

---

## 4. Architecture & Approach
The entropy core drives four parallel current-starved ring oscillators (3, 5, 7, and 9 stages) controlled by a single external bias input,  `VinVCO`. External biasing provides post-silicon tunability across PVT corners.


In pre-layout schematic sweeps, `VinVCO` was initially targeted around **1.05 V**. After full R+C parasitic extraction (`TT`, `3.3 V`, `27 °C`), post-layout characterization was verified at **`VinVCO = 1.65 V`** nominal, where the combined XOR output (`VO`) runs at **`125.90 MHz`** (down from **`159.92 MHz`** pre-layout). Sweeping `VinVCO` from 1.20 V to 2.10 V varies `VO` from `88.26 MHz` up to `136.75 MHz`, with 1.20 V to 1.50 V serving as the best low-power bring-up range so the XOR tree outputs full-swings.


Crossing to the digital domain, a **2-flip-flop synchronizer** aligns the asynchronous XOR output to the system clock domain. A **Von Neumann extractor** decimates bit pairs to remove bias, forwarding valid bits to the **BIST engine**. If either RCT or APT detects statistical degradation, `valid_out` deasserts to block compromised bits until entropy recovers. A buffering **UART TX** state machine packs validated bits into 8-bit serial frames for external capture.

---

## 5. Synthesis & Characterization Results

### Digital Logic Synthesis Footprint (GF180MCU)

| Module | Logic Type | Cell Count |
| :--- | :--- | :--- |
| **BIST** | Mixed | 125 |
| **UART TX** | Mixed | 102 |
| **Whitener** | Mixed | 7 |
| **Synchronizer** | Sequential | 2 |
| **Total Design** | **Combinational** | **168** |
| **Total Design** | **Sequential (DFFs)** | **68** |
| **Total Design** | **Overall Footprint** | **236** |


### Pre-Layout Nominal Analog Characterization & Statistical Verification
Simulated over a 100 us transient run (TT, 3.3 V, 27 °C) sampled at 10 MHz (1,000 contiguous bits).

| Parameter | Measurement |
| :--- | :--- |
| **Osc3 Frequency** | `212.91 MHz` |
| **Osc5 Frequency** | `124.27 MHz` |
| **Osc7 Frequency** | `91.25 MHz` |
| **Osc9 Frequency** | `71.78 MHz` |
| **Osc3 Random Jitter (RJ)** | `71.65 ps` |
| **Osc5 Random Jitter (RJ)** | `86.52 ps` |
| **Osc7 Random Jitter (RJ)** | `69.17 ps` |
| **Osc9 Random Jitter (RJ)** | `89.01 ps` |
| **Proportion of 1s** | 48.50% (Ideal 50%)|
| **Shannon Entropy** | 0.9994 bits/bit (Ideal 1.0000)|

### Post-Layout Analog Verification Summary
Simulated over a 1 us transient run (TT, 3.3 V, 27 °C, `VinVCO` = 1.65 V) on the R+C extracted netlist, alongside 500 ns PVT and bias sweeps. Full tables and plots are available in [**`signoff_reports/README.md`**](signoff_reports/README.md) ([nominal CSV](signoff_reports/pex_pre_vs_post_comparison.csv), [PVT/bias CSV](signoff_reports/pex_pvt_bias_summary.csv)).

| Parameter | Measurement |
| :--- | :--- |
| **Osc3 Frequency** | `172.58 MHz` |
| **Osc5 Frequency** | `95.41 MHz` |
| **Osc7 Frequency** | `68.33 MHz` |
| **Osc9 Frequency** | `53.96 MHz` |
| **XOR Output (`VO`) Frequency** | `125.90 MHz` |
| **Osc3 Period Jitter (RMS)** | `17.59 ps` |
| **Osc5 Period Jitter (RMS)** | `34.63 ps` |
| **Osc7 Period Jitter (RMS)** | `66.89 ps` |
| **Osc9 Period Jitter (RMS)** | `77.76 ps` |
| **`VO` Raw Duty Cycle** | 40.10% |
| **Nominal Supply Current** | 1.205 mA (3.98 mW) |
| **Worst-Case Slow `VO` (SS, 3.0 V, 125 °C)** | `78.01 MHz` (-0.03 to 3.02 V) |
| **Worst-Case Fast `VO` (FF, 3.6 V, -40 °C)** | `200.91 MHz` (1.92 mA avg) |
| **`VinVCO` Tuning Range (1.20 V to 2.10 V)** | `88.26 MHz` to `136.75 MHz` (`VO`) |


## 6. Simulation Waveforms

* **Post-Layout PEX Transient & PVT Summary:**

  ![Post-PEX Transient Waveforms](signoff_reports/plots/pex_all_oscillators_waveforms.png)

  ![PVT and Bias Summary](signoff_reports/plots/pex_pvt_bias_summary.png)

* **Pre-Layout Analog Transient:** Four current-starved ring oscillators (bottom) and rail-to-rail `0 V to 3.3 V` XOR-combined output (top).

  ![Analog Transient Simulation](docs/sim_results/RO_out.jpeg)

* **Digital Pipeline (`s1` to `s5`):**
  * Raw asynchronous input at macro boundary:

    ![Raw Bitstream Input](docs/sim_results/s1_input_to_dig_bbox.png)

  * 2-FF synchronizer alignment:

    ![2FF Synchronizer Output](docs/sim_results/s2_output_of_2ff_sync.png)

  * Von Neumann whitener extraction (`valid` assertion):

    ![Whitener Output](docs/sim_results/s3_output_of_whitener.png)

  * NIST SP 800-90B BIST (RCT & APT) real-time evaluation:

    ![BIST Evaluation](docs/sim_results/s4_output_of_bist_after_checks.png)

  * Framed 8-bit UART serial transmission (`uart_tx` + `uart_busy` back-pressure):

    ![UART Serial Output](docs/sim_results/s5_final_uart_serial_op.png)

---

## 7. Pinout (Block D, 10 Pins)
1. `VDD` (3.3 V)
2. `rst`
3. `clk`
4. `analog_raw_out`
5. `raw_bitstream_out`
6. `vin_vco`
7. `test_data_in`
8. `test_mode_en`
9. `data_serial_out`
10. `bist_flag_out`

---

## 8. Operating Assumptions & Test Plan
* **Process:** GF180MCU D (5LM)
* **Supply & Bias:** VDD = 3.3 V nominal; `VinVCO` externally tunable (1.20 V to 1.50 V recommended, 1.65 V nominal PEX signoff bias)
* **Completed Post-Layout Corners:** TT / FF / SS / FS / SF, VDD = 3.0 V to 3.6 V, -40 °C to 125 °C

* **Silicon Bring-Up & Test Plan:** See [`docs/Test_plan.md`](docs/Test_plan.md)

---

## 9. Appendix & Acknowledgments
* **Signoff Report:** [`signoff_reports/README.md`](signoff_reports/README.md)
* **GitHub Repository:** [adulu-bang/chipathon-2026-gf180mcu-padring](https://github.com/adulu-bang/chipathon-2026-gf180mcu-padring)
* **Proposal Slides:** [Slide Deck](https://docs.google.com/presentation/d/1zyiSy5pXFW7qDK3PnsmIJJ3JKncjwmS0C97lQ60cgV0/edit?usp=sharing)
* **Pin Requirements:** [Pinout Sheet](https://docs.google.com/spreadsheets/d/1vlf4bobqyBpes0OXRo3WkeBfvZ0Q98wy23-1s9zWPs0/edit?usp=sharing)
* **Schematic Review:** [Review Slides](https://docs.google.com/presentation/d/1rMAJ4osuEd0aIzgOALcpXQIVo0k_lUYP_h-90CUlhMc/edit?slide=id.g3f0c3192734_0_200#slide=id.g3f0c3192734_0_200)

This project was built using the Chipathon 2026 GF180MCU Padring wrapper, derived from `wafer-space/gf180mcu-project-template` and Juan Moya's `padring_gf180`. See `CREDITS.md` and `NOTICE` for upstream attribution.
