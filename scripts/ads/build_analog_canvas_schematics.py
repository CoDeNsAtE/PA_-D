"""
build_analog_canvas_schematics.py
=================================
Uses cascode-ai/analog-canvas (`canvas-local.mjs`) to draw textbook-quality
Razavi-style schematics (SVG + PNG + project.icproj.json) of our 2-MMIC
board-level PA Negative Group Delay (NGD) system:

  1. `folded_load_s1` : 6-Resonator Transformerless Folded Coupled-Resonator Load
                        (real drawn wires for Lx14, Cx36, Lx16 cross-couplings!)
  2. `pcb_cons12_ngd` : 2-Section Reflection-Type NGD Core (2x RO4350B 90-deg
                        Hybrids + 4x Folded Loads + ONLY 2 MMICs)
  3. `main`           : Wi-Fi 7 80 MHz 256-QAM PA + Duplexer Feedforward
                        Cancellation Testbench (10.5 dB -> 27.5 dB)

Outputs:
  - docs/analog-canvas/pa-ngd/project.icproj.json  (openable in Analog Canvas!)
  - docs/figures/analog_canvas/folded_load_cons12_s1.{png,svg}
  - docs/figures/analog_canvas/pcb_cons12_ngd_core.{png,svg}
  - docs/figures/analog_canvas/tb_wifi7_feedforward_cancel.{png,svg}
"""
import json
import os
import shutil
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DESIGN_JSON = os.path.join(REPO_ROOT, "ads", "signoff-data", "pcb_folded_designs.json")

AC_CLI = r"C:\Users\23093\.gemini\antigravity\brain\f5af4785-864b-4bcc-8ab2-87045fcd62bb\scratch\analog-canvas\scripts\canvas-local.mjs"
AC_HOME = r"C:\Users\23093\.gemini\antigravity\brain\f5af4785-864b-4bcc-8ab2-87045fcd62bb\scratch\ac_home"
AC_VERSION = "0.17.186"

PROJ_DIR = os.path.join(REPO_ROOT, "docs", "analog-canvas", "pa-ngd")
OUT_FIG_DIR = os.path.join(REPO_ROOT, "docs", "figures", "analog_canvas")
TMP_ACT_DIR = os.path.join(PROJ_DIR, "_actions")


def run_ac(args):
    env = os.environ.copy()
    env["ANALOG_CANVAS_HOME"] = AC_HOME
    cmd = ["node", AC_CLI] + args + ["--version", AC_VERSION]
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    if res.returncode != 0:
        print("CMD FAILED:", " ".join(cmd))
        print("STDOUT:", res.stdout)
        print("STDERR:", res.stderr)
        sys.exit(1)
    return res.stdout.strip()


def apply_actions(name, actions, cell=None):
    os.makedirs(TMP_ACT_DIR, exist_ok=True)
    fn = os.path.join(TMP_ACT_DIR, f"{name}.json")
    with open(fn, "w", encoding="utf-8") as fp:
        json.dump({"actions": actions}, fp, indent=2)
    args = ["apply", PROJ_DIR, fn]
    if cell:
        args += ["--cell", cell]
    out = run_ac(args)
    print(f"[apply {cell or 'main'}::{name}] {out}")


def fmt_pf(v):
    return f"{v:.3f}p"


def fmt_nh(v):
    if v >= 100:
        return f"{v:.1f}n"
    return f"{v:.2f}n"


def fmt_ohm(v):
    return f"{v:.0f}"


def build_folded_load_s1(ld):
    """Build 6-resonator transformerless folded load with real drawn arch wires."""
    N = ld["N"]
    dx = 200
    y_bus = 260
    y_rail = 300
    y_tank = 370
    y_gnd = 430
    x_node = {k: 190 + (k - 1) * dx for k in range(1, N + 1)}

    # Separate adjacent couplings vs cross-couplings
    adj = {}
    cross = []
    for cp in ld["couplings"]:
        i, j = cp["nodes"]
        if j == i + 1:
            adj[(i, j)] = cp
        else:
            cross.append(cp)

    place = [
        {"kind": "place-component", "symbol": "port", "reference": "RF_IN", "position": {"x": 40, "y": y_bus}},
        {
            "kind": "place-component", "symbol": "capacitor", "reference": "C01",
            "position": {"x": 110, "y": y_bus}, "rotation": 270,
            "parameters": {"value": fmt_pf(ld["C01_pF"])}, "showValue": True,
        },
    ]

    # Resonator shunt tanks
    for k in range(1, N + 1):
        xn = x_node[k]
        place.append({
            "kind": "place-component", "symbol": "inductor", "reference": f"L{k}",
            "position": {"x": xn - 40, "y": y_tank},
            "parameters": {"value": "2.0n"}, "showValue": True,
        })
        place.append({"kind": "place-component", "symbol": "ground", "id": f"gl{k}", "position": {"x": xn - 40, "y": y_gnd}})
        place.append({
            "kind": "place-component", "symbol": "capacitor", "id": f"c{k}", "reference": f"C{k}",
            "position": {"x": xn + 20, "y": y_tank},
            "parameters": {"value": fmt_pf(ld["C_sh_pF"][k - 1])}, "showValue": True,
        })
        place.append({"kind": "place-component", "symbol": "ground", "id": f"gc{k}", "position": {"x": xn + 20, "y": y_gnd}})
        rk = ld["R_sh_Ohm"][k - 1]
        if rk is not None and rk < 9.9e4:
            place.append({
                "kind": "place-component", "symbol": "resistor", "id": f"r{k}", "reference": f"R{k}",
                "position": {"x": xn + 70, "y": y_tank},
                "parameters": {"value": fmt_ohm(rk)}, "showValue": True,
            })
            place.append({"kind": "place-component", "symbol": "ground", "id": f"gr{k}", "position": {"x": xn + 70, "y": y_gnd}})

    # Adjacent series couplings along y_bus
    for k in range(1, N):
        cp = adj[(k, k + 1)]
        xm = x_node[k] + dx // 2
        if cp["type"] == "C":
            place.append({
                "kind": "place-component", "symbol": "capacitor", "reference": f"C{k}{k+1}",
                "position": {"x": xm, "y": y_bus}, "rotation": 270,
                "parameters": {"value": fmt_pf(cp["val"])}, "showValue": True,
            })
        else:
            place.append({
                "kind": "place-component", "symbol": "inductor", "reference": f"L{k}{k+1}",
                "position": {"x": xm, "y": y_bus}, "rotation": 270,
                "parameters": {"value": fmt_nh(cp["val"])}, "showValue": True,
            })

    # Folded cross-couplings arched cleanly above y_bus (3 distinct altitudes!)
    # Order: (1,4) at y=180, (3,6) at y=100, (1,6) at y=20
    arch_rows = {(1, 4): 180, (3, 6): 100, (1, 6): 20}
    for idx, cp in enumerate(cross):
        i, j = cp["nodes"]
        ya = arch_rows.get((i, j), 180 - idx * 80)
        xa = (x_node[i] + x_node[j]) // 2
        # Keep on 10-unit grid
        xa = int(round(xa / 10.0) * 10)
        if cp["type"] == "C":
            place.append({
                "kind": "place-component", "symbol": "capacitor", "reference": f"Cx{i}{j}",
                "position": {"x": xa, "y": ya}, "rotation": 270,
                "parameters": {"value": fmt_pf(cp["val"])}, "showValue": True,
            })
        else:
            place.append({
                "kind": "place-component", "symbol": "inductor", "reference": f"Lx{i}{j}",
                "position": {"x": xa, "y": ya}, "rotation": 270,
                "parameters": {"value": fmt_nh(cp["val"])}, "showValue": True,
            })

    apply_actions("s1_place", place, cell="folded_load_s1")

    # Wire everything cleanly using explicit orthogonal paths!
    wires = [
        {"kind": "connect", "from": {"kind": "pin", "instance": "RF_IN", "pin": "P"}, "to": {"kind": "pin", "instance": "C01", "pin": "1"}},
    ]

    # Connect main horizontal chain between C01 and adjacent couplings via each node x_node[k]
    def adj_ref(k):
        cp = adj[(k, k + 1)]
        return f"C{k}{k+1}" if cp["type"] == "C" else f"L{k}{k+1}"

    # Node 1 horizontal segment: C01.2 -> adj(1).1
    wires.append({"kind": "connect", "from": {"kind": "pin", "instance": "C01", "pin": "2"}, "to": {"kind": "pin", "instance": adj_ref(1), "pin": "1"}})
    # Nodes 2..N-1 horizontal segments: adj(k-1).2 -> adj(k).1
    for k in range(2, N):
        wires.append({"kind": "connect", "from": {"kind": "pin", "instance": adj_ref(k - 1), "pin": "2"}, "to": {"kind": "pin", "instance": adj_ref(k), "pin": "1"}})
    # Node N stub from adj(N-1).2 to x_node[N]
    wires.append({
        "kind": "connect",
        "from": {"kind": "pin", "instance": adj_ref(N - 1), "pin": "2"},
        "to": {"kind": "pin", "instance": f"L{N}", "pin": "1"},
        "via": [{"x": x_node[N], "y": y_bus}, {"x": x_node[N], "y": y_rail}, {"x": x_node[N] - 40, "y": y_rail}],
    })

    # Connect shunt tanks 1..N-1 onto the y_bus wire at (x_node[k], y_bus), and tank N onto (x_node[N], y_rail)
    for k in range(1, N + 1):
        xn = x_node[k]
        # Ground pins
        wires.append({"kind": "connect", "from": {"kind": "pin", "instance": f"L{k}", "pin": "2"}, "to": {"kind": "pin", "instance": f"gl{k}", "pin": "0"}})
        wires.append({"kind": "connect", "from": {"kind": "pin", "instance": f"C{k}", "pin": "2"}, "to": {"kind": "pin", "instance": f"gc{k}", "pin": "0"}})
        rk = ld["R_sh_Ohm"][k - 1]
        if rk is not None and rk < 9.9e4:
            wires.append({"kind": "connect", "from": {"kind": "pin", "instance": f"R{k}", "pin": "2"}, "to": {"kind": "pin", "instance": f"gr{k}", "pin": "0"}})

        if k < N:
            # Drop from bus at (xn, y_bus) to L_k.1 via y_rail
            wires.append({
                "kind": "connect",
                "from": {"kind": "wire-at", "point": {"x": xn, "y": y_bus}},
                "to": {"kind": "pin", "instance": f"L{k}", "pin": "1"},
                "via": [{"x": xn, "y": y_rail}, {"x": xn - 40, "y": y_rail}],
            })
        # Tap C_k.1 onto (xn, y_rail)
        wires.append({
            "kind": "connect",
            "from": {"kind": "wire-at", "point": {"x": xn, "y": y_rail}},
            "to": {"kind": "pin", "instance": f"C{k}", "pin": "1"},
            "via": [{"x": xn + 20, "y": y_rail}],
        })
        if rk is not None and rk < 9.9e4:
            wires.append({
                "kind": "connect",
                "from": {"kind": "wire-at", "point": {"x": xn + 20, "y": y_rail}},
                "to": {"kind": "pin", "instance": f"R{k}", "pin": "1"},
                "via": [{"x": xn + 70, "y": y_rail}],
            })

    # Folded cross-coupling arch wires!
    # 1) Lx14: n1 (190, y_bus) <-> n4 (670, y_bus) at y=180
    wires.append({
        "kind": "connect",
        "from": {"kind": "wire-at", "point": {"x": x_node[1], "y": y_bus}},
        "to": {"kind": "pin", "instance": "Lx14", "pin": "1"},
        "via": [{"x": x_node[1], "y": 180}],
    })
    wires.append({
        "kind": "connect",
        "from": {"kind": "pin", "instance": "Lx14", "pin": "2"},
        "to": {"kind": "wire-at", "point": {"x": x_node[4], "y": y_bus}},
        "via": [{"x": x_node[4], "y": 180}],
    })
    # 2) Cx36: n3 (510, y_bus) <-> n6 (990, y_bus) at y=100
    wires.append({
        "kind": "connect",
        "from": {"kind": "wire-at", "point": {"x": x_node[3], "y": y_bus}},
        "to": {"kind": "pin", "instance": "Cx36", "pin": "1"},
        "via": [{"x": x_node[3], "y": 100}],
    })
    wires.append({
        "kind": "connect",
        "from": {"kind": "pin", "instance": "Cx36", "pin": "2"},
        "to": {"kind": "wire-at", "point": {"x": x_node[6], "y": y_bus}},
        "via": [{"x": x_node[6], "y": 100}],
    })
    # 3) Lx16: taps onto n1 vertical riser at (190, 180) and n6 vertical riser at (990, 100)
    wires.append({
        "kind": "connect",
        "from": {"kind": "wire-at", "point": {"x": x_node[1], "y": 180}},
        "to": {"kind": "pin", "instance": "Lx16", "pin": "1"},
        "via": [{"x": x_node[1], "y": 20}],
    })
    wires.append({
        "kind": "connect",
        "from": {"kind": "pin", "instance": "Lx16", "pin": "2"},
        "to": {"kind": "wire-at", "point": {"x": x_node[6], "y": 100}},
        "via": [{"x": x_node[6], "y": 20}],
    })

    apply_actions("s1_wire", wires, cell="folded_load_s1")

    # Add textbook net labels n1..n6 and clean label preset + collision-free arrange
    labels = [{"kind": "apply-label-preset", "preset": "textbook"}]
    for k in range(1, N + 1):
        labels.append({
            "kind": "add-label",
            "target": {"kind": "pin", "instance": f"L{k}", "pin": "1"},
            "text": f"n{k}",
            "position": {"x": x_node[k] - 10, "y": 248},
        })
    labels.append({"kind": "arrange-labels", "instanceIds": [f"c{k}" for k in range(1, N + 1)] + ["r2", "r5"], "side": "right"})
    apply_actions("s1_labels", labels, cell="folded_load_s1")


def build_pcb_cons12_ngd(d_c12):
    """Build 2-MMIC Direct-RF PCB NGD Core schematic (2 Hybrids + 4 Loads + 2 MMICs)."""
    # First create stub cells for Hybrid90 and LoadS2 so they render as clean textbook blocks
    apply_actions("ngd_create_blocks", [
        {"kind": "create-cell", "id": "hyb90", "name": "RO4350B 90° Hybrid"},
        {"kind": "create-cell", "id": "folded_load_s2", "name": "Folded Load S2 (6-Res)"},
    ])

    # Define 4 ports on hyb90: IN (west -20), CPL (west +20), THRU (east -20), ISO (east +20)
    apply_actions("hyb_ports", [
        {"kind": "place-component", "symbol": "port", "reference": "IN", "position": {"x": 40, "y": 40}},
        {"kind": "place-component", "symbol": "port", "reference": "CPL", "position": {"x": 40, "y": 100}},
        {"kind": "place-component", "symbol": "port", "reference": "THRU", "position": {"x": 160, "y": 40}, "mirror": "horizontal"},
        {"kind": "place-component", "symbol": "port", "reference": "ISO", "position": {"x": 160, "y": 100}, "mirror": "horizontal"},
    ], cell="hyb90")
    apply_actions("hyb_sym", [
        {
            "kind": "set-cell-symbol-pins",
            "pins": [
                {"name": "IN", "side": "west", "offset": -20},
                {"name": "CPL", "side": "west", "offset": 20},
                {"name": "THRU", "side": "east", "offset": -20},
                {"name": "ISO", "side": "east", "offset": 20},
            ],
        },
        {"kind": "set-cell-symbol-size", "width": 120, "height": 80},
    ], cell="hyb90")

    # Configure folded_load_s1 and folded_load_s2 block symbols (compact 1-pin box)
    apply_actions("s1_sym", [
        {"kind": "set-cell-symbol-pins", "pins": [{"name": "RF_IN", "side": "west", "offset": 0}]},
        {"kind": "set-cell-symbol-size", "width": 120, "height": 60},
    ], cell="folded_load_s1")

    apply_actions("s2_port", [
        {"kind": "place-component", "symbol": "port", "reference": "RF_IN", "position": {"x": 40, "y": 60}},
    ], cell="folded_load_s2")
    apply_actions("s2_sym", [
        {"kind": "set-cell-symbol-pins", "pins": [{"name": "RF_IN", "side": "west", "offset": 0}]},
        {"kind": "set-cell-symbol-size", "width": 120, "height": 60},
    ], cell="folded_load_s2")

    # Place Section 1 & Section 2 inside pcb_cons12_ngd
    g1 = f"{d_c12['mmic1_gain_dB']:.1f}dB"
    g2 = f"{d_c12['mmic2_gain_dB']:.1f}dB"
    apply_actions("ngd_place", [
        {"kind": "place-component", "symbol": "port", "reference": "IN", "position": {"x": 40, "y": 180}},
        {"kind": "place-cell", "childDocumentId": "hyb90", "reference": "XHYB1", "placement": {"position": {"x": 180, "y": 200}}},
        {"kind": "place-cell", "childDocumentId": "folded_load_s1", "reference": "XLD1A", "placement": {"position": {"x": 380, "y": 100}}},
        {"kind": "place-cell", "childDocumentId": "folded_load_s1", "reference": "XLD1B", "placement": {"position": {"x": 180, "y": 320}}},
        {
            "kind": "place-component", "symbol": "voltage-amplifier", "reference": "XMMIC1",
            "position": {"x": 380, "y": 220},
            "parameters": {"gain": g1}, "showValue": True,
        },
        {"kind": "place-cell", "childDocumentId": "hyb90", "reference": "XHYB2", "placement": {"position": {"x": 580, "y": 240}}},
        {"kind": "place-cell", "childDocumentId": "folded_load_s2", "reference": "XLD2A", "placement": {"position": {"x": 780, "y": 140}}},
        {"kind": "place-cell", "childDocumentId": "folded_load_s2", "reference": "XLD2B", "placement": {"position": {"x": 580, "y": 360}}},
        {
            "kind": "place-component", "symbol": "voltage-amplifier", "reference": "XMMIC2",
            "position": {"x": 780, "y": 260},
            "parameters": {"gain": g2}, "showValue": True,
        },
        {"kind": "place-component", "symbol": "port", "reference": "OUT", "position": {"x": 880, "y": 260}, "mirror": "horizontal"},
    ], cell="pcb_cons12_ngd")

    apply_actions("ngd_wire", [
        {"kind": "connect", "from": {"kind": "pin", "instance": "IN", "pin": "P"}, "to": {"kind": "pin", "instance": "XHYB1", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XHYB1", "pin": "THRU"}, "to": {"kind": "pin", "instance": "XLD1A", "pin": "RF_IN"}, "via": [{"x": 280, "y": 180}, {"x": 280, "y": 100}]},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XHYB1", "pin": "CPL"}, "to": {"kind": "pin", "instance": "XLD1B", "pin": "RF_IN"}, "via": [{"x": 80, "y": 220}, {"x": 80, "y": 320}]},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XHYB1", "pin": "ISO"}, "to": {"kind": "pin", "instance": "XMMIC1", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XMMIC1", "pin": "OUT"}, "to": {"kind": "pin", "instance": "XHYB2", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XHYB2", "pin": "THRU"}, "to": {"kind": "pin", "instance": "XLD2A", "pin": "RF_IN"}, "via": [{"x": 680, "y": 220}, {"x": 680, "y": 140}]},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XHYB2", "pin": "CPL"}, "to": {"kind": "pin", "instance": "XLD2B", "pin": "RF_IN"}, "via": [{"x": 480, "y": 260}, {"x": 480, "y": 360}]},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XHYB2", "pin": "ISO"}, "to": {"kind": "pin", "instance": "XMMIC2", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XMMIC2", "pin": "OUT"}, "to": {"kind": "pin", "instance": "OUT", "pin": "P"}},
    ], cell="pcb_cons12_ngd")

    apply_actions("ngd_labels", [
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XMMIC1"}, "text": "MMIC1"},
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XMMIC2"}, "text": "MMIC2"},
        {"kind": "apply-label-preset", "preset": "textbook"},
    ], cell="pcb_cons12_ngd")

    # Configure pcb_cons12_ngd block symbol for Top-Level Testbench
    apply_actions("ngd_sym", [
        {
            "kind": "set-cell-symbol-pins",
            "pins": [
                {"name": "IN", "side": "west", "offset": 0},
                {"name": "OUT", "side": "east", "offset": 0},
            ],
        },
        {"kind": "set-cell-symbol-size", "width": 140, "height": 60},
    ], cell="pcb_cons12_ngd")


def build_top_wifi7_tb():
    """Build Top-Level Wi-Fi 7 PA Feedforward Cancellation System Testbench."""
    y1, y2, y3 = 80, 220, 380
    apply_actions("tb_place", [
        {"kind": "place-component", "symbol": "port", "reference": "WiFi7_IN", "position": {"x": 40, "y": y2}},

        # Branch 1: Reference 0 ns path
        {"kind": "place-component", "symbol": "voltage-amplifier", "reference": "XREF", "position": {"x": 200, "y": y1}, "parameters": {"gain": "0dB"}, "showValue": True},
        {"kind": "place-component", "symbol": "resistor", "reference": "R_ref", "position": {"x": 300, "y": y1 + 40}, "parameters": {"value": "50"}, "showValue": True},
        {"kind": "place-component", "symbol": "ground", "id": "g_ref", "position": {"x": 300, "y": y1 + 80}},
        {"kind": "place-component", "symbol": "port", "reference": "V_REF", "position": {"x": 360, "y": y1}, "mirror": "horizontal"},

        # Branch 2: PA + Duplexer (+2.24 ns, WITHOUT NGD) -> CD = 10.5 dB
        {"kind": "place-component", "symbol": "voltage-amplifier", "reference": "XPA1", "position": {"x": 200, "y": y2}, "parameters": {"gain": "18dB"}, "showValue": True},
        {"kind": "place-component", "symbol": "transmission-line", "id": "tdup1", "reference": "XT_DUP1", "position": {"x": 340, "y": y2}, "parameters": {"z0": "50", "td": "2.24n"}, "showReference": False, "showValue": False},
        {"kind": "place-component", "symbol": "ground", "id": "gt1a", "position": {"x": 320, "y": y2 + 40}},
        {"kind": "place-component", "symbol": "ground", "id": "gt1b", "position": {"x": 360, "y": y2 + 40}},
        {"kind": "place-component", "symbol": "voltage-amplifier", "reference": "XCPL1", "position": {"x": 490, "y": y2}, "parameters": {"gain": "-18dB"}, "showValue": True},
        {"kind": "place-component", "symbol": "resistor", "reference": "R_pa", "position": {"x": 580, "y": y2 + 40}, "parameters": {"value": "50"}, "showValue": True},
        {"kind": "place-component", "symbol": "ground", "id": "g_pa", "position": {"x": 580, "y": y2 + 80}},
        {"kind": "place-component", "symbol": "port", "reference": "V_PA_NO_NGD", "position": {"x": 640, "y": y2}, "mirror": "horizontal"},

        # Branch 3: PA + Duplexer (+2.24 ns) + 2-MMIC PCB NGD (-2.24 ns) -> CD = 27.5 dB!
        {"kind": "place-component", "symbol": "voltage-amplifier", "reference": "XPA2", "position": {"x": 200, "y": y3}, "parameters": {"gain": "18dB"}, "showValue": True},
        {"kind": "place-component", "symbol": "transmission-line", "id": "tdup2", "reference": "XT_DUP2", "position": {"x": 340, "y": y3}, "parameters": {"z0": "50", "td": "2.24n"}, "showReference": False, "showValue": False},
        {"kind": "place-component", "symbol": "ground", "id": "gt2a", "position": {"x": 320, "y": y3 + 40}},
        {"kind": "place-component", "symbol": "ground", "id": "gt2b", "position": {"x": 360, "y": y3 + 40}},
        {"kind": "place-component", "symbol": "voltage-amplifier", "reference": "XCPL2", "position": {"x": 490, "y": y3}, "parameters": {"gain": "-18dB"}, "showValue": True},
        {"kind": "place-cell", "childDocumentId": "pcb_cons12_ngd", "reference": "X_NGD", "placement": {"position": {"x": 660, "y": y3}}},
        {"kind": "place-component", "symbol": "resistor", "reference": "R_ff", "position": {"x": 790, "y": y3 + 40}, "parameters": {"value": "50"}, "showValue": True},
        {"kind": "place-component", "symbol": "ground", "id": "g_ff", "position": {"x": 790, "y": y3 + 80}},
        {"kind": "place-component", "symbol": "port", "reference": "V_FF_WITH_NGD", "position": {"x": 850, "y": y3}, "mirror": "horizontal"},
    ])

    apply_actions("tb_wire", [
        # Input distribution trunk at x=100
        {"kind": "connect", "from": {"kind": "pin", "instance": "WiFi7_IN", "pin": "P"}, "to": {"kind": "pin", "instance": "XPA1", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "wire-at", "point": {"x": 100, "y": y2}}, "to": {"kind": "pin", "instance": "XREF", "pin": "IN"}, "via": [{"x": 100, "y": y1}]},
        {"kind": "connect", "from": {"kind": "wire-at", "point": {"x": 100, "y": y2}}, "to": {"kind": "pin", "instance": "XPA2", "pin": "IN"}, "via": [{"x": 100, "y": y3}]},

        # Branch 1
        {"kind": "connect", "from": {"kind": "pin", "instance": "XREF", "pin": "OUT"}, "to": {"kind": "pin", "instance": "V_REF", "pin": "P"}},
        {"kind": "connect", "from": {"kind": "wire-at", "point": {"x": 300, "y": y1}}, "to": {"kind": "pin", "instance": "R_ref", "pin": "1"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "R_ref", "pin": "2"}, "to": {"kind": "pin", "instance": "g_ref", "pin": "0"}},

        # Branch 2
        {"kind": "connect", "from": {"kind": "pin", "instance": "XPA1", "pin": "OUT"}, "to": {"kind": "pin", "instance": "tdup1", "pin": "P1"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "tdup1", "pin": "N1"}, "to": {"kind": "pin", "instance": "gt1a", "pin": "0"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "tdup1", "pin": "N2"}, "to": {"kind": "pin", "instance": "gt1b", "pin": "0"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "tdup1", "pin": "P2"}, "to": {"kind": "pin", "instance": "XCPL1", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XCPL1", "pin": "OUT"}, "to": {"kind": "pin", "instance": "V_PA_NO_NGD", "pin": "P"}},
        {"kind": "connect", "from": {"kind": "wire-at", "point": {"x": 580, "y": y2}}, "to": {"kind": "pin", "instance": "R_pa", "pin": "1"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "R_pa", "pin": "2"}, "to": {"kind": "pin", "instance": "g_pa", "pin": "0"}},

        # Branch 3
        {"kind": "connect", "from": {"kind": "pin", "instance": "XPA2", "pin": "OUT"}, "to": {"kind": "pin", "instance": "tdup2", "pin": "P1"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "tdup2", "pin": "N1"}, "to": {"kind": "pin", "instance": "gt2a", "pin": "0"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "tdup2", "pin": "N2"}, "to": {"kind": "pin", "instance": "gt2b", "pin": "0"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "tdup2", "pin": "P2"}, "to": {"kind": "pin", "instance": "XCPL2", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "XCPL2", "pin": "OUT"}, "to": {"kind": "pin", "instance": "X_NGD", "pin": "IN"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "X_NGD", "pin": "OUT"}, "to": {"kind": "pin", "instance": "V_FF_WITH_NGD", "pin": "P"}},
        {"kind": "connect", "from": {"kind": "wire-at", "point": {"x": 790, "y": y3}}, "to": {"kind": "pin", "instance": "R_ff", "pin": "1"}},
        {"kind": "connect", "from": {"kind": "pin", "instance": "R_ff", "pin": "2"}, "to": {"kind": "pin", "instance": "g_ff", "pin": "0"}},
    ])

    apply_actions("tb_labels", [
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XREF"}, "text": "BUF_REF"},
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XPA1"}, "text": "PA_MAIN"},
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XCPL1"}, "text": "CPL_ATT"},
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XPA2"}, "text": "PA_MAIN2"},
        {"kind": "set-display-alias", "target": {"kind": "instance", "reference": "XCPL2"}, "text": "CPL_ATT2"},
        {"kind": "annotate", "text": "TL_DUP (+2.24ns, 50Ω)", "position": {"x": 340, "y": y2 - 26}, "alignment": "middle"},
        {"kind": "annotate", "text": "TL_DUP2 (+2.24ns, 50Ω)", "position": {"x": 340, "y": y3 - 26}, "alignment": "middle"},
        {"kind": "apply-label-preset", "preset": "textbook"},
    ])


def main():
    with open(DESIGN_JSON, "r", encoding="utf-8") as fp:
        data = json.load(fp)
    d_c12 = data["designs"]["pcb_cons12_qu250"]

    if os.path.exists(PROJ_DIR):
        shutil.rmtree(PROJ_DIR)
    os.makedirs(OUT_FIG_DIR, exist_ok=True)

    run_ac(["new", PROJ_DIR, "--name", "PA_NGD_2MMIC_BoardLevel"])

    # Create hierarchical Cells
    apply_actions("create_cells", [
        {"kind": "create-cell", "id": "folded_load_s1", "name": "Folded Load S1 (6-Res)"},
        {"kind": "create-cell", "id": "pcb_cons12_ngd", "name": "PCB_Cons12_NGD (-2.24ns)"},
    ])

    build_folded_load_s1(d_c12["sec1"])
    build_pcb_cons12_ngd(d_c12)
    build_top_wifi7_tb()

    # Export PNG & SVG for all 3 key schematics!
    exports = [
        ("folded_load_s1", "folded_load_cons12_s1"),
        ("pcb_cons12_ngd", "pcb_cons12_ngd_core"),
        (None, "tb_wifi7_feedforward_cancel"),
    ]
    for cell, stem in exports:
        for ext in ("png", "svg"):
            out_path = os.path.join(OUT_FIG_DIR, f"{stem}.{ext}")
            args = [ext, PROJ_DIR, out_path]
            if cell:
                args += ["--cell", cell]
            run_ac(args)
            print(f"Exported {out_path} ({os.path.getsize(out_path)} bytes)")

    # Remove temp action json dir so docs/analog-canvas/pa-ngd stays clean
    if os.path.exists(TMP_ACT_DIR):
        shutil.rmtree(TMP_ACT_DIR)
    print("ALL Analog Canvas schematics generated cleanly!")


if __name__ == "__main__":
    main()
