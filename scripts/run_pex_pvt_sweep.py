#!/usr/bin/env python3
"""
scripts/run_pex_pvt_sweep.py
Runs PVT corner sweep (TT/FF/SS/FS/SF) and VinVCO bias sweep on
pex/ring_oscillator_final_pex.spice with configurable transient stop time.
"""

import argparse
import csv
import os
import subprocess
import numpy as np
from run_pre_post_pex import PEX_SPICE, parse_subckt_ports, discover_pex_boundary_nets, detect_nominal_vbias

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PVT_DIR = os.path.join(REPO_ROOT, "pex", "pvt_runs")
REPORT_DIR = os.path.join(REPO_ROOT, "signoff_reports")

CORNERS = [
    ("TT_Nom", "typical", 3.3, 27),
    ("FF_Fast", "ff", 3.6, -40),
    ("SS_Slow", "ss", 3.0, 125),
    ("FS_Cold", "fs", 3.3, -40),
    ("SF_Hot", "sf", 3.3, 125),
]


def run_single_corner(tag, lib_sec, vdd, temp, vbias, tstop_ns, ports, ro_nodes):
    pdk_root = os.environ.get("PDK_ROOT", "/foss/pdks")
    port_connect = {"vdd": "vdd", "gnd": "vss_net", "vinvco": "vinvco", "vo": "vo"}
    inst_pins = " ".join(port_connect[p.lower()] for p in ports)
    sp_path = os.path.join(PVT_DIR, f"tb_{tag}.spice")
    dat_path = os.path.join(PVT_DIR, f"{tag}.dat")

    probes = [f"v(xro.{n.lower()})" for n in ro_nodes] + ["v(vo)", "i(VDD)"]

    netlist = f"""* PVT Corner: {tag} ({lib_sec}, VDD={vdd}V, T={temp}C, VinVCO={vbias}V, tstop={tstop_ns}ns)
.include "{pdk_root}/gf180mcuD/libs.tech/ngspice/design.ngspice"
.lib "{pdk_root}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice" {lib_sec}
.include "{PEX_SPICE}"

.temp {temp}
VDD vdd 0 PULSE(0 {vdd} 0 2n 1n 1 1)
VSS vss_net 0 DC 0
VBIAS vinvco 0 DC {vbias}
CLOAD vo 0 50f

XRO {inst_pins} ring_oscillator_final

.options method=gear reltol=1e-3 abstol=1e-12 chgtol=1e-15
.tran 25p {tstop_ns}n
.control
set wr_singlescale
set wr_vecnames
run
wrdata {dat_path} {" ".join(probes)}
quit
.endc
.end
"""
    with open(sp_path, "w") as f:
        f.write(netlist)

    subprocess.run(["ngspice", "-b", sp_path], capture_output=True, text=True, check=True)

    with open(dat_path, "r") as f:
        header = f.readline().strip().split()
    data = np.loadtxt(dat_path, skiprows=1)
    t = data[:, 0]
    m = t >= 50e-9
    ts = t[m]

    def measure_freq(col_idx):
        vs = data[m, col_idx]
        vmid = 0.5 * (np.min(vs) + np.max(vs))
        r_idx = np.where((vs[:-1] < vmid) & (vs[1:] >= vmid))[0]
        if len(r_idx) < 4:
            return 0.0
        dv = np.where((vs[r_idx + 1] - vs[r_idx]) == 0, 1e-18, vs[r_idx + 1] - vs[r_idx])
        tr = ts[r_idx] + ((vmid - vs[r_idx]) / dv) * (ts[r_idx + 1] - ts[r_idx])
        return round(float(1.0 / (np.mean(np.diff(tr)) * 1e6)), 2)

    v_xro_cols = [idx for idx, h in enumerate(header) if h.lower().startswith("v(xro.")]
    ranked_freqs = sorted([measure_freq(idx) for idx in v_xro_cols], reverse=True)

    row = {"corner": tag, "model": lib_sec, "vdd_v": vdd, "temp_c": temp, "vbias_v": vbias}
    for sig, freq_val in zip(("osc3", "osc5", "osc7", "osc9"), ranked_freqs):
        row[f"{sig}_mhz"] = freq_val

    for idx, col in enumerate(header):
        low = col.lower()
        if low == "v(vo)":
            vs = data[m, idx]
            row["vo_mhz"] = measure_freq(idx)
            row["vo_vmin_v"] = round(float(np.min(vs)), 3)
            row["vo_vmax_v"] = round(float(np.max(vs)), 3)
        elif "i(vdd)" in low:
            row["ivdd_avg_ua"] = round(float(np.mean(-data[m, idx]) * 1e6), 2)
    return row


def main():
    parser = argparse.ArgumentParser(description="Run PEX PVT and bias sweeps.")
    parser.add_argument("--tstop", type=float, default=500.0, help="Transient stop time per corner (ns)")
    parser.add_argument("--vbias", type=float, default=None, help="Nominal VinVCO bias voltage (V)")
    args = parser.parse_args()

    os.makedirs(PVT_DIR, exist_ok=True)
    ports = parse_subckt_ports(PEX_SPICE)
    ro_nodes = discover_pex_boundary_nets(PEX_SPICE)
    vbias_nom = args.vbias if args.vbias is not None else detect_nominal_vbias(1.65)

    rows = []
    for tag, lib_sec, vdd, temp in CORNERS:
        print(f"[RUN] Corner {tag} ({lib_sec}, {vdd}V, {temp}C, tstop={args.tstop}ns)...", flush=True)
        rows.append(run_single_corner(tag, lib_sec, vdd, temp, vbias_nom, args.tstop, ports, ro_nodes))

    for vb in (1.20, 1.50, 1.80, 2.10):
        tag = f"Bias_{vb:.2f}V"
        print(f"[RUN] Bias sweep {tag} (tstop={args.tstop}ns)...", flush=True)
        rows.append(run_single_corner(tag, "typical", 3.3, 27, vb, args.tstop, ports, ro_nodes))

    csv_out = os.path.join(REPORT_DIR, "pex_pvt_bias_summary.csv")
    with open(csv_out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n[SAVED] PVT & Bias sweep table -> {csv_out}")
    for r in rows:
        print(" ", r)


if __name__ == "__main__":
    main()
