#!/usr/bin/env python3
"""
scripts/run_pre_post_pex.py
Runs Pre-PEX (schematic) vs. Post-PEX (extracted R+C) NGSpice transient
simulations for ring_oscillator_final at TT, 3.3 V, 27 C, tracing the
4 oscillator output nets (osc3, osc5, osc7, osc9) feeding the XOR tree.
"""

import argparse
from collections import Counter
import glob
import os
import re
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRE_SPICE = os.path.join(REPO_ROOT, "src", "analog", "spice", "ring_oscillator_final.spice")
PEX_SPICE = os.path.join(REPO_ROOT, "pex", "ring_oscillator_final_pex.spice")
PEX_DIR = os.path.join(REPO_ROOT, "pex")
REPORT_DIR = os.path.join(REPO_ROOT, "signoff_reports")


def detect_nominal_vbias(default_vbias=1.65):
    for path in glob.glob(os.path.join(REPO_ROOT, "src", "analog", "**", "*"), recursive=True):
        if os.path.isfile(path) and path.endswith((".spice", ".cir", ".sp", ".sch")):
            try:
                text = open(path, errors="ignore").read()
                m = re.search(r"(?:vinvco|vbias)\s+\S+\s+(?:dc\s+)?([0-9]*\.?[0-9]+)", text, re.I)
                if m:
                    val = float(m.group(1))
                    if 0.3 <= val <= 3.3:
                        print(f"[INFO] Detected nominal VinVCO = {val} V from {os.path.relpath(path, REPO_ROOT)}")
                        return val
            except Exception:
                pass
    print(f"[INFO] Using nominal VinVCO = {default_vbias} V (override with --vbias)")
    return default_vbias


def read_logical_lines(spice_path):
    lines = []
    with open(spice_path, "r", errors="ignore") as f:
        for raw in f:
            s = raw.strip()
            if not s or s.startswith("*"):
                continue
            if s.startswith("+") and lines:
                lines[-1] += " " + s[1:].strip()
            else:
                lines.append(s)
    return lines


def parse_subckt_ports(spice_path):
    for line in read_logical_lines(spice_path):
        if line.lower().startswith(".subckt ring_oscillator_final"):
            return line.split()[2:]
    sys.exit(f"[ERROR] Could not find .subckt ring_oscillator_final in {spice_path}")


def discover_pex_boundary_nets(pex_path):
    """
    Finds the 4 exact oscillator output nets (osc3, osc5, osc7, osc9) where a
    3.3V MOSFET drain/source (ring oscillator) drives a 5.0V MOSFET gate (XOR2).
    """
    lines = read_logical_lines(pex_path)
    in_top = False
    top_lines = []
    for line in lines:
        low = line.lower()
        if low.startswith(".subckt ring_oscillator_final"):
            in_top = True
            continue
        if in_top and low.startswith(".ends"):
            break
        if in_top:
            top_lines.append(line)

    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    fets = []
    for line in top_lines:
        toks = line.split()
        prefix = toks[0][0].upper()
        if prefix == "R" and len(toks) >= 4:
            union(toks[1], toks[2])
        elif prefix in ("X", "M") and len(toks) >= 6 and "fet_" in toks[5].lower():
            fets.append((toks[1], toks[2], toks[3], toks[5].lower()))

    excluded = {"vdd", "gnd", "vinvco", "vo"}
    excl_clusters = {find(p) for p in ("VDD", "GND", "VinVCO", "VO", "vdd", "gnd", "vinvco", "vo")}

    ds_03v3 = set()
    gate_05v0 = {}

    for d, g, s, model in fets:
        if "03v3" in model:
            for term in (d, s):
                c = find(term)
                if c not in excl_clusters and term.split(".")[0].lower() not in excluded:
                    ds_03v3.add(c)
        elif "05v0" in model:
            c = find(g)
            if c not in excl_clusters and g.split(".")[0].lower() not in excluded:
                gate_05v0[c] = g

    shared = sorted(ds_03v3 & set(gate_05v0.keys()))
    return [gate_05v0[c] for c in shared]

def build_testbench(mode, spice_include, ports, probe_nodes, vdd, vbias, tstop_ns, dat_path):
    pdk_root = os.environ.get("PDK_ROOT", "/foss/pdks")
    port_connect = {"vdd": "vdd", "gnd": "vss_net", "vinvco": "vinvco", "vo": "vo"}
    inst_pins = " ".join(port_connect[p.lower()] for p in ports)

    stdcell_inc = ""
    if mode == "pre":
        stdcell_inc = f'.include "{pdk_root}/gf180mcuD/libs.ref/gf180mcu_fd_sc_mcu7t5v0/spice/gf180mcu_fd_sc_mcu7t5v0.spice"'

    probe_vecs = [f"v(xro.{n.lower()})" for n in probe_nodes] + ["v(vo)", "i(VDD)"]
    wrdata_line = "wrdata " + dat_path + " " + " ".join(probe_vecs)

    return f"""* {mode.upper()}-PEX Nominal Transient Testbench (TT, {vdd}V, 27C)
.include "{pdk_root}/gf180mcuD/libs.tech/ngspice/design.ngspice"
.lib "{pdk_root}/gf180mcuD/libs.tech/ngspice/sm141064.ngspice" typical
{stdcell_inc}
.include "{spice_include}"

.temp 27
.param vdd_val={vdd}
.param vbias_val={vbias}

VDD vdd 0 PULSE(0 {{vdd_val}} 0 2n 1n 1 1)
VSS vss_net 0 DC 0
VBIAS vinvco 0 DC {{vbias_val}}
CLOAD vo 0 50f

XRO {inst_pins} ring_oscillator_final

.options method=gear reltol=1e-3 abstol=1e-12 chgtol=1e-15
.tran 20p {tstop_ns}n

.control
set wr_singlescale
set wr_vecnames
run
meas tran vo_max MAX v(vo) FROM=50n TO={tstop_ns}n
meas tran vo_min MIN v(vo) FROM=50n TO={tstop_ns}n
meas tran ivdd_avg AVG i(VDD) FROM=50n TO={tstop_ns}n
print vo_max vo_min ivdd_avg
{wrdata_line}
quit
.endc
.end
"""


def main():
    parser = argparse.ArgumentParser(description="Run Pre-PEX and Post-PEX NGSpice simulations.")
    parser.add_argument("--vbias", type=float, default=None, help="Nominal VinVCO bias voltage (V)")
    parser.add_argument("--vdd", type=float, default=3.3, help="Supply voltage VDD (V)")
    parser.add_argument("--tstop", type=float, default=300.0, help="Transient stop time (ns)")
    args = parser.parse_args()

    pre_ports = parse_subckt_ports(PRE_SPICE)
    pex_ports = parse_subckt_ports(PEX_SPICE)
    pre_nodes = ["osc3", "osc5", "osc7", "osc9"]
    pex_nodes = discover_pex_boundary_nets(PEX_SPICE)

    print(f"[INFO] Pre-PEX ports : {pre_ports} | Probed RO nodes: {pre_nodes}")
    print(f"[INFO] Post-PEX ports: {pex_ports} | Probed RO nodes: {pex_nodes}")
    if len(pex_nodes) != 4:
        sys.exit(f"[ERROR] Expected 4 boundary RO nodes in PEX netlist, found {len(pex_nodes)}: {pex_nodes}")

    vbias = args.vbias if args.vbias is not None else detect_nominal_vbias(1.65)
    os.makedirs(PEX_DIR, exist_ok=True)
    os.makedirs(REPORT_DIR, exist_ok=True)

    runs = [
        ("pre", PRE_SPICE, pre_ports, pre_nodes, os.path.join(PEX_DIR, "tb_pre_pex_nominal.spice"),
         os.path.join(PEX_DIR, "pre_pex_waveforms.dat"), os.path.join(REPORT_DIR, "pre_pex_nominal_tt.log")),
        ("post", PEX_SPICE, pex_ports, pex_nodes, os.path.join(PEX_DIR, "tb_post_pex_nominal.spice"),
         os.path.join(PEX_DIR, "post_pex_waveforms.dat"), os.path.join(REPORT_DIR, "post_pex_nominal_tt.log")),
    ]

    for mode, sp_file, ports, nodes, tb_path, dat_path, log_path in runs:
        tb_text = build_testbench(mode, sp_file, ports, nodes, args.vdd, vbias, args.tstop, dat_path)
        with open(tb_path, "w") as f:
            f.write(tb_text)
        print(f"\n[RUN] Executing NGSpice ({mode.upper()}-PEX) -> {log_path}")
        res = subprocess.run(["ngspice", "-b", tb_path], capture_output=True, text=True)
        with open(log_path, "w") as lf:
            lf.write(res.stdout + "\n" + res.stderr)
        if res.returncode != 0:
            print(res.stderr[-1500:])
            sys.exit(f"[ERROR] NGSpice failed for {mode}-PEX. Check {log_path}")
        for line in res.stdout.splitlines():
            if any(k in line.lower() for k in ("vo_max", "vo_min", "ivdd_avg")):
                print("  ", line)

    print("\n[SUCCESS] Both Pre-PEX and Post-PEX simulations completed.")


if __name__ == "__main__":
    main()
