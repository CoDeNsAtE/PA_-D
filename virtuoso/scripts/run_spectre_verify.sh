#!/usr/bin/env bash
set -eo pipefail
source /etc/env/icfb

SIM="$HOME/workspace/sim_PA_NGD"
mkdir -p "$SIM/touchstone" "$SIM/tran"

echo "=== 1. Running Cadence Spectre 20.1 SP on Virtuoso OA Netlists ==="
for tb in tb_ngd_baseline6 tb_ngd_cons_coeq12 tb_ngd_cons_cascade tb_ngd_aggr_pure16; do
  SRC="$HOME/simulation/$tb/spectre/schematic/netlist/input.scs"
  DST="$SIM/touchstone/${tb}_sp.scs"
  S2P="$SIM/touchstone/${tb}.s2p"
  # Copy exact Virtuoso OA netlist and enable Touchstone s2p output + finer 0.5MHz grid to 450MHz
  python3 - "$SRC" "$DST" "$S2P" <<'PY'
import re, sys
src, dst, s2p = sys.argv[1], sys.argv[2], sys.argv[3]
txt = open(src, 'r', encoding='utf-8').read()
txt = re.sub(
    r'sp sp ports=\[PORT1 PORT2\].*?annotate=status',
    f'sp sp ports=[PORT1 PORT2] start=0.1M stop=450M step=0.5M donoise=no file="{s2p}" datafmt=touchstone annotate=status',
    txt, flags=re.S
)
open(dst, 'w', encoding='utf-8').write(txt)
PY
  spectre -64 +log "$SIM/touchstone/${tb}.log" -raw "$SIM/touchstone/${tb}.raw" "$DST" >/dev/null
  echo "[SP OK] $tb -> $(wc -l < "$S2P") lines"
done

echo "=== 2. Running Cadence Spectre 20.1 Transient Gaussian Pulse Advance ==="
# Generate band-limited Gaussian pulse PWL: peak at t0=50ns, sigma=5.0ns (99.99% energy < 130 MHz)
python3 - "$SIM/tran/gauss_5ns.pwl" <<'PY'
import math, sys
out = sys.argv[1]
t0, sig = 50e-9, 5.0e-9
with open(out, 'w') as f:
    for i in range(1001):
        t = i * 0.1e-9  # 0 to 100 ns, 0.1 ns step
        v = math.exp(-0.5 * ((t - t0) / sig) ** 2)
        f.write(f"{t:.12e} {v:.12e}\n")
PY

# Extract pure subckt definitions directly from Virtuoso OA netlists (zero duplication!)
python3 - "$HOME/simulation" "$SIM/tran/tb_tran_gaussian.scs" "$SIM/tran/gauss_5ns.pwl" <<'PY'
import os, re, sys
sim_root, out_scs, pwl_path = sys.argv[1], sys.argv[2], sys.argv[3]

def grab_subckt(tb, sub_name):
    txt = open(f"{sim_root}/{tb}/spectre/schematic/netlist/input.scs").read()
    m = re.search(rf'(subckt {sub_name}\b.*?ends {sub_name})', txt, re.S)
    assert m, f"Missing {sub_name} in {tb}"
    return m.group(1)

s_biq  = grab_subckt("tb_ngd_baseline6",    "ngd_biquad_stage")
s_bes4 = grab_subckt("tb_ngd_cons_cascade", "ext_bpf_bessel4")
s_base = grab_subckt("tb_ngd_baseline6",    "ngd_baseline_bessel6")
s_cons = grab_subckt("tb_ngd_cons_coeq12",  "ngd_cons_coeq12")
s_aggr = grab_subckt("tb_ngd_aggr_pure16",  "ngd_aggr_pure16")

net = f"""// PA_NGD Spectre Transient Verification (Subcircuits extracted directly from Virtuoso OA)
simulator lang=spectre
global 0

{s_biq}

{s_bes4}

{s_base}

{s_cons}

{s_aggr}

// Band-limited Gaussian pulse source (t0=50ns, sigma=5.0ns -> BW < 130 MHz)
// 2V open-circuit with 50-ohm source impedance -> 1.0V peak at matched 50-ohm DUT input!
Vsrc (vsrc_int 0) vsource type=pwl file="{pwl_path}" scale=2.0
Rsrc_base (vsrc_int vin_base) resistor r=50
Rsrc_cons (vsrc_int vin_cons) resistor r=50
Rsrc_casc (vsrc_int vin_casc) resistor r=50
Rsrc_aggr (vsrc_int vin_aggr) resistor r=50

// Reference matched 50-ohm input node (1.0V peak at t=50.0ns)
Rsrc_ref (vsrc_int v_in) resistor r=50
Rload_ref (v_in 0) resistor r=50

// 4 DUTs terminated in 50 ohm
I_BASE (vin_base v_base) ngd_baseline_bessel6
R_BASE (v_base 0) resistor r=50

I_CONS (vin_cons v_cons) ngd_cons_coeq12
R_CONS (v_cons 0) resistor r=50

I_EXT  (vin_casc v_ext_mid) ext_bpf_bessel4
I_CASC (v_ext_mid v_casc) ngd_cons_coeq12
R_CASC (v_casc 0) resistor r=50

I_AGGR (vin_aggr v_aggr) ngd_aggr_pure16
R_AGGR (v_aggr 0) resistor r=50

simulatorOptions options reltol=1e-4 vabstol=1e-7 iabstol=1e-12 temp=27.0 gmin=1e-12
tran tran stop=100n maxstep=50p errpreset=conservative
save v_in v_base v_cons v_casc v_aggr
"""
open(out_scs, 'w').write(net)
PY

spectre -64 -format psfascii +log "$SIM/tran/tran.log" -raw "$SIM/tran/tran.raw" "$SIM/tran/tb_tran_gaussian.scs" >/dev/null
echo "[TRAN OK] psfascii size: $(wc -l < "$SIM/tran/tran.raw/tran.tran.tran") lines"
