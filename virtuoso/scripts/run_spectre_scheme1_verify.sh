#!/usr/bin/env bash
set -eo pipefail
source /etc/env/icfb

SIM="$HOME/workspace/sim_PA_NGD_scheme1"
mkdir -p "$SIM/touchstone" "$SIM/noise" "$SIM/tran"

echo "=== 1. Running Cadence Spectre 20.1 SP + Noise on Scheme 1 Virtuoso OA Netlists ==="
for tb in tb_s1_cons12_bandA tb_s1_cons12_cascade_bandA tb_s1_aggr16_bandA tb_s1_cons12_bandB tb_s1_cons12_cascade_bandB; do
  SRC="$HOME/simulation/$tb/spectre/schematic/netlist/input.scs"
  DST="$SIM/touchstone/${tb}_sp.scs"
  S2P="$SIM/touchstone/${tb}.s2p"
  python3 - "$SRC" "$DST" "$S2P" "$tb" <<'PY'
import re, sys
src, dst, s2p, tb = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
txt = open(src, 'r', encoding='utf-8').read()
if 'bandA' in tb:
    fstart, fstop, fstep = '3.05G', '3.95G', '1M'
else:
    fstart, fstop, fstep = '2.0G', '5.0G', '2M'
txt = re.sub(
    r'sp sp ports=\[PORT1 PORT2\].*?annotate=status',
    f'sp sp ports=[PORT1 PORT2] start={fstart} stop={fstop} step={fstep} donoise=yes oprobe=PORT2 iprobe=PORT1 file="{s2p}" datafmt=touchstone annotate=status',
    txt, flags=re.S
)
open(dst, 'w', encoding='utf-8').write(txt)
PY
  spectre -64 -format psfascii +log "$SIM/touchstone/${tb}.log" -raw "$SIM/touchstone/${tb}.raw" "$DST" >/dev/null
  echo "[SP+NOISE OK] $tb -> $(wc -l < "$S2P") lines"
done

echo "=== 2. Extracting Noise Figure Curves from Spectre psfascii ==="
python3 - "$SIM/touchstone" "$SIM/noise/s1_nf_curves.json" <<'PY'
import glob, json, os, sys
tdir, out_json = sys.argv[1], sys.argv[2]
res = {}
for tb in ['tb_s1_cons12_bandA', 'tb_s1_cons12_cascade_bandA', 'tb_s1_aggr16_bandA', 'tb_s1_cons12_bandB', 'tb_s1_cons12_cascade_bandB']:
    raw_dir = os.path.join(tdir, f'{tb}.raw')
    # Spectre saves SP noise in sp.noise.sp (or sp.sp)
    cands = [os.path.join(raw_dir, 'sp.noise.sp'), os.path.join(raw_dir, 'sp.sp')]
    p = next((c for c in cands if os.path.exists(c)), None)
    if not p:
        continue
    freqs, nfs = [], []
    cur_f = None
    in_val = False
    with open(p, 'r', errors='ignore') as f:
        for line in f:
            s = line.strip()
            if s == 'VALUE':
                in_val = True; continue
            if s == 'END':
                break
            if not in_val:
                continue
            if s.startswith('"freq"'):
                cur_f = float(s.split()[-1])
            elif (s.startswith('"NF"') or s.startswith('"nf"')) and cur_f is not None:
                val = float(s.split()[-1])
                freqs.append(cur_f)
                nfs.append(val)
    res[tb] = {'freq_Hz': freqs, 'NF_dB': nfs}
    print(f"[NF] {tb} ({os.path.basename(p)}): {len(freqs)} pts")
with open(out_json, 'w') as f:
    json.dump(res, f)
PY

echo "=== 3. Running Direct 3.5 GHz RF-Modulated Gaussian Pulse Transient ==="
# Carrier f0 = 3.496784237 GHz (geometric center of 3.35-3.65 GHz), Gaussian envelope sigma=5.0 ns, peak at t0=45 ns
# Sample at 50 GHz (20 ps step, >14 pts per 3.5 GHz RF cycle) from 0 to 90 ns
python3 - "$SIM/tran/rf_gauss_3p5g.pwl" <<'PY'
import math, sys
out = sys.argv[1]
f0 = math.sqrt(3.35e9 * 3.65e9)
t0, sig = 45e-9, 5.0e-9
dt = 20e-12
N = int(round(90e-9 / dt)) + 1
with open(out, 'w') as f:
    for i in range(N):
        t = i * dt
        env = math.exp(-0.5 * ((t - t0) / sig) ** 2)
        v = env * math.cos(2.0 * math.pi * f0 * (t - t0))
        f.write(f"{t:.12e} {v:.12e}\n")
PY

# Assemble pure Virtuoso OA subcircuits into RF transient testbench
python3 - "$HOME/simulation" "$SIM/tran/tb_s1_tran_rf.scs" "$SIM/tran/rf_gauss_3p5g.pwl" <<'PY'
import re, sys
sim_root, out_scs, pwl_path = sys.argv[1], sys.argv[2], sys.argv[3]

def grab_all_subckts(tb):
    txt = open(f"{sim_root}/{tb}/spectre/schematic/netlist/input.scs").read()
    return re.findall(r'(subckt\s+(\S+)\b.*?ends\s+\2)', txt, re.S)

seen = {}
order = []
for tb in ['tb_s1_cons12_cascade_bandA', 'tb_s1_aggr16_bandA']:
    for body, name in grab_all_subckts(tb):
        if name not in seen:
            seen[name] = body
            order.append(name)

sub_block = "\n\n".join(seen[n] for n in order)

net = f"""// PA_NGD Scheme 1 Direct-RF 3.5 GHz Modulated Gaussian Pulse Transient Verification
// All subcircuits extracted directly from Virtuoso OA netlists
simulator lang=spectre
global 0

{sub_block}

// 3.497 GHz RF-modulated Gaussian pulse (sigma=5.0ns, peak at t=45ns)
Vsrc (vsrc_int 0) vsource type=pwl file="{pwl_path}" scale=2.0
Rsrc_ref  (vsrc_int v_in)    resistor r=50
Rload_ref (v_in 0)           resistor r=50

Rsrc_cons (vsrc_int vin_c)   resistor r=50
I_CONS    (vin_c v_cons)     s1_cons12_bandA
R_CONS    (v_cons 0)         resistor r=50

Rsrc_casc (vsrc_int vin_k)   resistor r=50
I_EXT     (vin_k v_mid)      s1_ext_bessel4_bandA
I_CASC    (v_mid v_casc)     s1_cons12_bandA
R_CASC    (v_casc 0)         resistor r=50

Rsrc_aggr (vsrc_int vin_a)   resistor r=50
I_AGGR    (vin_a v_aggr)     s1_aggr16_bandA
R_AGGR    (v_aggr 0)         resistor r=50

simulatorOptions options reltol=1e-4 vabstol=1e-7 iabstol=1e-12 temp=27.0 gmin=1e-12
tran tran stop=90n maxstep=20p errpreset=conservative
save v_in v_cons v_casc v_aggr
"""
open(out_scs, 'w').write(net)
PY

spectre -64 -format psfascii +log "$SIM/tran/tran.log" -raw "$SIM/tran/tran.raw" "$SIM/tran/tb_s1_tran_rf.scs" >/dev/null
echo "[TRAN RF OK] psfascii size: $(wc -l < "$SIM/tran/tran.raw/tran.tran.tran") lines"
