#!/usr/bin/env bash
set -eo pipefail
source /etc/env/icfb

SIM="$HOME/workspace/sim_PA_NGD_real"
mkdir -p "$SIM/sp_noise" "$SIM/stb" "$SIM/tran" "$SIM/hb" "$SIM/mc"

echo "========================================================================"
echo "1. Spectre 20.1 SP + Noise Figure (0.1..450 MHz + 3 GHz wide peak check)"
echo "========================================================================"
for tb in tb_ngd_cons_real tb_ngd_cons_cascade_real tb_ngd_aggr_real; do
  SRC="$HOME/simulation/$tb/spectre/schematic/netlist/input.scs"
  DST="$SIM/sp_noise/${tb}_sp.scs"
  S2P="$SIM/sp_noise/${tb}.s2p"
  S2P_W="$SIM/sp_noise/${tb}_wide.s2p"
  python3 - "$SRC" "$DST" "$S2P" "$S2P_W" <<'PY'
import re, sys
src, dst, s2p, s2p_w = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
txt = open(src, 'r', encoding='utf-8').read()
# Replace default sp with fine SP+Noise (saving psfascii NF + Touchstone s2p) + wide 3GHz SP
new_an = (
    f'sp sp ports=[PORT1 PORT2] start=0.1M stop=450M step=0.5M donoise=yes '
    f'oprobe=PORT2 iprobe=PORT1 file="{s2p}" datafmt=touchstone annotate=status\n'
    f'sp_wide sp ports=[PORT1 PORT2] start=5M stop=3000M step=5M donoise=no '
    f'file="{s2p_w}" datafmt=touchstone annotate=status'
)
txt = re.sub(r'sp sp ports=\[PORT1 PORT2\].*?annotate=status', new_an, txt, flags=re.S)
open(dst, 'w', encoding='utf-8').write(txt)
PY
  spectre -64 -format psfascii +log "$SIM/sp_noise/${tb}.log" -raw "$SIM/sp_noise/${tb}.raw" "$DST" >/dev/null
  echo "[SP+NF OK] $tb -> $(wc -l < "$S2P") lines"
done

echo "========================================================================"
echo "2. Spectre 20.1 Native STB Loop Stability Analysis (Middlebrook/Tian)"
echo "========================================================================"
for tb in tb_stb_cons_real tb_stb_aggr_real; do
  SRC="$HOME/simulation/$tb/spectre/schematic/netlist/input.scs"
  DST="$SIM/stb/${tb}.scs"
  cp "$SRC" "$DST"
  spectre -64 -format psfascii +log "$SIM/stb/${tb}.log" -raw "$SIM/stb/${tb}.raw" "$DST" >/dev/null
  echo "[STB OK] $tb"
  grep -E "Gain margin|Phase margin" "$SIM/stb/${tb}.log" || true
done

echo "========================================================================"
echo "3. Spectre 20.1 Transient Gaussian Pulse (Real Hardware BIBO Stability)"
echo "========================================================================"
python3 - "$HOME/simulation" "$SIM/tran/tb_tran_real.scs" "$HOME/workspace/sim_PA_NGD/tran/gauss_5ns.pwl" <<'PY'
import os, re, sys
sim_root, out_scs, pwl_path = sys.argv[1], sys.argv[2], sys.argv[3]

if not os.path.exists(pwl_path):
    os.makedirs(os.path.dirname(pwl_path), exist_ok=True)
    import math
    with open(pwl_path, 'w') as f:
        for i in range(1001):
            t = i * 0.1e-9
            f.write(f"{t:.12e} {math.exp(-0.5*((t-50e-9)/5e-9)**2):.12e}\n")

def grab_subckt(tb, sub_name):
    txt = open(f"{sim_root}/{tb}/spectre/schematic/netlist/input.scs").read()
    m = re.search(rf'(subckt {sub_name}\b.*?ends {sub_name})', txt, re.S)
    assert m, f"Missing {sub_name} in {tb}"
    return m.group(1)

s_op   = grab_subckt("tb_ngd_cons_real",         "opamp_hs_macro")
s_ind  = grab_subckt("tb_ngd_cons_real",         "ind_smd_220n")
s_biq  = grab_subckt("tb_ngd_cons_real",         "ngd_biquad_par_real")
s_bes4 = grab_subckt("tb_ngd_cons_cascade_real", "ext_bpf_bessel4_real")
s_cons = grab_subckt("tb_ngd_cons_real",         "ngd_cons_coeq12_real")
s_aggr = grab_subckt("tb_ngd_aggr_real",         "ngd_aggr_pure16_real")

net = f"""// PA_NGD Real Hardware Transient Verification (10 GHz Op-Amp + QL=60 SMD L0=220nH)
simulator lang=spectre
global 0

{s_op}

{s_ind}

{s_biq}

{s_bes4}

{s_cons}

{s_aggr}

Vsrc (vsrc_int 0) vsource type=pwl file="{pwl_path}" scale=2.0
Rsrc_ref  (vsrc_int v_in)       resistor r=50 isnoisy=no
Rload_ref (v_in 0)              resistor r=50 isnoisy=no
Rsrc_cons (vsrc_int vin_cons)   resistor r=50 isnoisy=no
Rsrc_casc (vsrc_int vin_casc)   resistor r=50 isnoisy=no
Rsrc_aggr (vsrc_int vin_aggr)   resistor r=50 isnoisy=no

I_CONS (vin_cons v_cons) ngd_cons_coeq12_real
R_CONS (v_cons 0) resistor r=50 isnoisy=no

I_EXT  (vin_casc v_mid)  ext_bpf_bessel4_real
I_CASC (v_mid v_casc)    ngd_cons_coeq12_real
R_CASC (v_casc 0) resistor r=50 isnoisy=no

I_AGGR (vin_aggr v_aggr) ngd_aggr_pure16_real
R_AGGR (v_aggr 0) resistor r=50 isnoisy=no

simulatorOptions options reltol=1e-4 vabstol=1e-7 iabstol=1e-12 temp=27.0 gmin=1e-12
tran tran stop=100n maxstep=50p errpreset=conservative
save v_in v_cons v_casc v_aggr
"""
open(out_scs, 'w').write(net)
PY
spectre -64 -format psfascii +log "$SIM/tran/tran_real.log" -raw "$SIM/tran/tran_real.raw" "$SIM/tran/tb_tran_real.scs" >/dev/null
echo "[TRAN REAL OK] psfascii lines: $(wc -l < "$SIM/tran/tran_real.raw/tran.tran.tran")"

echo "========================================================================"
echo "4. Spectre 20.1 Large-Signal Linearity (HB P1dB + Two-Tone IIP3, Vsat=1.5V)"
echo "========================================================================"
python3 - "$HOME/simulation" "$SIM/hb" <<'PY'
import os, re, subprocess, sys, math, json
sim_root, hb_dir = sys.argv[1], sys.argv[2]

def grab_subckt(tb, sub_name):
    txt = open(f"{sim_root}/{tb}/spectre/schematic/netlist/input.scs").read()
    m = re.search(rf'(subckt {sub_name}\b.*?ends {sub_name})', txt, re.S)
    assert m, f"Missing {sub_name} in {tb}"
    return m.group(1)

s_op   = grab_subckt("tb_ngd_cons_real",         "opamp_hs_macro")
s_ind  = grab_subckt("tb_ngd_cons_real",         "ind_smd_220n")
s_biq  = grab_subckt("tb_ngd_cons_real",         "ngd_biquad_par_real")
s_bes4 = grab_subckt("tb_ngd_cons_cascade_real", "ext_bpf_bessel4_real")
s_cons = grab_subckt("tb_ngd_cons_real",         "ngd_cons_coeq12_real")
s_aggr = grab_subckt("tb_ngd_aggr_real",         "ngd_aggr_pure16_real")

# Replace linear output vcvs E3 in opamp_hs_macro with smooth LTC6409 soft-clipper:
#   V_out_int = Vsat * tanh(V(N_P2) / Vsat), Vsat = 1.5 V (3 Vpp single-ended swing!)
s_op_nl = re.sub(
    r'E3\s+\(([^\)]+)\)\s+vcvs\s+gain=1',
    r'E3 (\1) bsource v=1.5*tanh(v(N_P2)/1.5)',
    s_op
)
# Wait: ensure E3 node list has 2 terminals for bsource!
# Extract E3 positive terminal name:
m_e3 = re.search(r'E3\s+\((\S+)\s+0\s+(\S+)\s+0\)\s+vcvs\s+gain=1', s_op)
assert m_e3, f"Could not parse E3 in:\n{s_op}"
e3_out, e3_in = m_e3.group(1), m_e3.group(2)
s_op_nl = re.sub(
    r'E3\s+\([^\)]+\)\s+vcvs\s+gain=1',
    f'E3 ({e3_out} 0) bsource v=1.5*tanh(v({e3_in})/1.5)',
    s_op
)

base_header = f"""simulator lang=spectre
global 0
{s_op_nl}
{s_ind}
{s_biq}
{s_bes4}
{s_cons}
{s_aggr}
"""

def parse_hb_spectrum(raw_file):
    """Parse psfascii hb.fd.qpss / hb.fd.hb file for VOUT complex phasors keyed by frequency."""
    txt = open(raw_file, 'r', errors='ignore').read()
    specs = {}
    in_val = False
    cur_f = None
    for line in txt.splitlines():
        ls = line.strip()
        if ls == 'VALUE':
            in_val = True
            continue
        if not in_val:
            continue
        if ls.startswith('"freq"'):
            parts = ls.split()
            try:
                cur_f = float(parts[1])
            except ValueError:
                cur_f = None
        elif ls.startswith('"VOUT"') and cur_f is not None:
            m = re.search(r'\(([-+0-9.eE]+)\s+([-+0-9.eE]+)\)', ls)
            if m:
                specs[round(cur_f)] = complex(float(m.group(1)), float(m.group(2)))
    return specs

def vpeak_to_dbm50(vp):
    # Power into 50 ohm load: P = vp^2 / (2 * 50) = vp^2 / 100
    p_w = (vp * vp) / 100.0
    return 10.0 * math.log10(max(p_w, 1e-30) * 1000.0)

hb_results = {}
duts = [
    ("cons_real",         "I_DUT (VIN VOUT) ngd_cons_coeq12_real"),
    ("cons_cascade_real", "I_EXT (VIN VMID) ext_bpf_bessel4_real\nI_DUT (VMID VOUT) ngd_cons_coeq12_real"),
    ("aggr_real",         "I_DUT (VIN VOUT) ngd_aggr_pure16_real"),
]

for tag, dut_line in duts:
    # A) Two-tone HB for In-Band IIP3: f1=74MHz, f2=76MHz (grid=2MHz -> fund=2MHz, f1=37*2M, f2=38*2M, IM3=36*2M & 39*2M)
    # Using single-tone HB with fund=2MHz and 45 harmonics is ultra-fast & exact!
    pin_2t = -25.0 if tag != "aggr_real" else -30.0
    # Wait: use 2-tone HB natively: freqs=[74M 76M] maxharms=[3 3]
    scs_iip3 = os.path.join(hb_dir, f"{tag}_iip3.scs")
    raw_iip3 = os.path.join(hb_dir, f"{tag}_iip3.raw")
    net_iip3 = base_header + f"""
PORT1 (VIN 0) port r=50 num=1 type=sine fundname="f1" freq=74M dbm={pin_2t} fundname2="f2" freq2=76M dbm2={pin_2t}
{dut_line}
PORT2 (VOUT 0) port r=50 num=2 type=dc
simulatorOptions options reltol=1e-5 vabstol=1e-8 iabstol=1e-13 temp=27.0
hb hb funds=["f1" "f2"] maxharms=[3 3] oversample=[2 2] errpreset=conservative
save VOUT
"""
    open(scs_iip3, 'w').write(net_iip3)
    subprocess.run(["spectre", "-64", "-format", "psfascii", "+log", os.path.join(hb_dir, f"{tag}_iip3.log"),
                    "-raw", raw_iip3, scs_iip3], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    # Find fd file in raw_iip3
    fd_files = [f for f in os.listdir(raw_iip3) if '.fd.' in f]
    sp = parse_hb_spectrum(os.path.join(raw_iip3, fd_files[0]))
    p_fund = vpeak_to_dbm50(abs(sp.get(74000000, 1e-15)))
    p_im3  = vpeak_to_dbm50(abs(sp.get(72000000, 1e-15)))
    iip3_inb = pin_2t + (p_fund - p_im3) / 2.0
    oip3_inb = p_fund + (p_fund - p_im3) / 2.0

    # B) Single-tone P1dB sweep: stop cleanly as soon as compression >= 1.2 dB!
    def find_p1db(freq_mhz, pin_list):
        gains = []
        g0 = None
        for pin in pin_list:
            scs_p = os.path.join(hb_dir, f"{tag}_p1db_{freq_mhz}.scs")
            raw_p = os.path.join(hb_dir, f"{tag}_p1db_{freq_mhz}.raw")
            net_p = base_header + f"""
PORT1 (VIN 0) port r=50 num=1 type=sine fundname="f1" freq={freq_mhz}M dbm={pin}
{dut_line}
PORT2 (VOUT 0) port r=50 num=2 type=dc
simulatorOptions options reltol=1e-4 vabstol=1e-7 temp=27.0
hb hb funds=["f1"] maxharms=[7] oversample=[4]
save VOUT
"""
            open(scs_p, 'w').write(net_p)
            r = subprocess.run(["spectre", "-64", "-format", "psfascii", "-raw", raw_p, scs_p],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if r.returncode != 0:
                break
            fds = [f for f in os.listdir(raw_p) if '.fd.' in f]
            if not fds:
                break
            sp1 = parse_hb_spectrum(os.path.join(raw_p, fds[0]))
            pout = vpeak_to_dbm50(abs(sp1.get(int(freq_mhz * 1e6), 1e-15)))
            g_cur = pout - pin
            if g0 is None:
                g0 = g_cur
            gains.append((pin, pout, g_cur))
            if (g0 - g_cur) >= 1.2:
                break
        p1db = gains[-1][0]
        for i in range(1, len(gains)):
            comp = g0 - gains[i][2]
            if comp >= 1.0:
                comp_prev = g0 - gains[i - 1][2]
                t = (1.0 - comp_prev) / max(comp - comp_prev, 1e-9)
                p1db = gains[i - 1][0] + t * (gains[i][0] - gains[i - 1][0])
                break
        return round(p1db, 2), round(g0, 2)

    p1db_inb, g_75 = find_p1db(75, [-30, -10, -2, 1, 3, 5, 7, 9, 11])
    p1db_oob, g_220 = find_p1db(220, [-65, -50, -45, -40, -35, -30, -26, -22, -18, -14, -10, -6, -2])
    hb_results[tag] = dict(
        iip3_inb_dbm=round(iip3_inb, 2),
        oip3_inb_dbm=round(oip3_inb, 2),
        p1db_inb_75M_dbm=p1db_inb,
        gain_75M_db=g_75,
        p1db_oob_220M_dbm=p1db_oob,
        gain_220M_db=g_220,
    )
    print(f"[HB OK] {tag:18s} | InBand IIP3={iip3_inb:+6.2f} dBm, P1dB(75M)={p1db_inb:+6.2f} dBm | OOB P1dB(220M)={p1db_oob:+6.2f} dBm (G220={g_220:+.1f} dB)")

open(os.path.join(hb_dir, "hb_linearity_summary.json"), 'w').write(json.dumps(hb_results, indent=2))
PY

echo "========================================================================"
echo "5. Spectre 20.1 Parallel Monte Carlo Yield (N=100 runs x 2 BOM grades)"
echo "========================================================================"
python3 - "$HOME/simulation" "$SIM/mc" <<'PY'
import concurrent.futures, json, math, os, random, re, subprocess, sys
import numpy as np

sim_root, mc_dir = sys.argv[1], sys.argv[2]

def parse_s2p(path):
    freqs, s21 = [], []
    for line in open(path):
        ls = line.strip()
        if not ls or ls[0] in ('!', '#'):
            continue
        p = ls.split()
        if len(p) >= 9:
            freqs.append(float(p[0]))
            s21.append(complex(float(p[3]), float(p[4])))
    return np.array(freqs), np.array(s21)

def eval_s2p_metrics(freqs, s21):
    mag = 20.0 * np.log10(np.abs(s21) + 1e-30)
    ph = np.unwrap(np.angle(s21))
    tg = -np.gradient(ph, 2.0 * np.pi * freqs)
    inb = (freqs >= 2e6) & (freqs <= 150e6)
    pb = float(np.max(mag[inb]) - np.min(mag[inb]))
    A = float(np.max(mag) - mag[0])
    tg_in = tg[inb]
    tg_mid = 0.5 * (np.max(tg_in) + np.min(tg_in))
    rip = 100.0 * 0.5 * (np.max(tg_in) - np.min(tg_in)) / max(abs(tg_mid), 1e-15)
    ngd = -float(tg_mid) * 1e9
    fom = (-float(tg_mid) * 2.0 * np.pi * 300e6) / math.sqrt(max(A, 1e-6))
    return pb, A, ngd, rip, fom

def perturb_netlist(base_txt, rng, sig_rc, sig_l, sig_gbw):
    """Independently perturb every Rz/Rp/Cz/Cp/Lval/ESR and op-amp C1 (GBW) in Spectre netlist!"""
    def repl_param(m):
        key, val_s, unit = m.group(1), m.group(2), m.group(3)
        v = float(val_s)
        if key in ('Rz', 'Rp', 'Cz', 'Cp'):
            v *= (1.0 + rng.gauss(0.0, sig_rc))
        elif key in ('Lval',):
            v *= (1.0 + rng.gauss(0.0, sig_l))
        elif key in ('ESR',):
            v *= (1.0 + rng.gauss(0.0, 0.05))  # +-15% (3sigma) inductor Q variation!
        return f"{key}={v:.6g}{unit}"
    txt = re.sub(r'\b(Rz|Rp|Cz|Cp|Lval|ESR)=([0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?)([pnuMk]?)', repl_param, base_txt)
    # Perturb op-amp GBW via C1=15.915f in opamp_hs_macro (+-10% 3-sigma GBW spread)
    c1_val = 15.915 * (1.0 + rng.gauss(0.0, sig_gbw))
    txt = txt.replace('c=15.915f', f'c={c1_val:.4f}f')
    return txt

def run_one_mc(args):
    tb, grade, idx, base_txt, sig_rc, sig_l, sig_gbw = args
    rng = random.Random(10000 * hash((tb, grade)) + idx)
    sub_dir = os.path.join(mc_dir, f"{tb}_{grade}")
    os.makedirs(sub_dir, exist_ok=True)
    scs = os.path.join(sub_dir, f"run_{idx:03d}.scs")
    s2p = os.path.join(sub_dir, f"run_{idx:03d}.s2p")
    raw = os.path.join(sub_dir, f"run_{idx:03d}.raw")
    txt = perturb_netlist(base_txt, rng, sig_rc, sig_l, sig_gbw)
    txt = re.sub(
        r'sp sp ports=\[PORT1 PORT2\].*?annotate=status',
        f'sp sp ports=[PORT1 PORT2] start=1M stop=450M step=2M donoise=no file="{s2p}" datafmt=touchstone annotate=status',
        txt, flags=re.S
    )
    open(scs, 'w').write(txt)
    subprocess.run(["spectre", "-64", "-raw", raw, scs], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    f, s21 = parse_s2p(s2p)
    res = eval_s2p_metrics(f, s21)
    # Clean raw/scs immediately to save disk space
    os.remove(scs)
    os.remove(s2p)
    subprocess.run(["rm", "-rf", raw], check=False)
    return res

N_RUNS = 100
grades = [
    ("std_1pct_rc_2pct_l",  0.01/3.0,  0.02/3.0,  0.10/3.0),   # 3sigma: +-1% R/C, +-2% L, +-10% GBW
    ("prec_0p5pct_trimmed", 0.005/3.0, 0.005/3.0, 0.10/3.0),   # 3sigma: +-0.5% R/C/L (trimmed), +-10% GBW
]

mc_summary = {}
for tb in ["tb_ngd_cons_real", "tb_ngd_cons_cascade_real", "tb_ngd_aggr_real"]:
    base_txt = open(f"{sim_root}/{tb}/spectre/schematic/netlist/input.scs").read()
    mc_summary[tb] = {}
    for gname, s_rc, s_l, s_gbw in grades:
        tasks = [(tb, gname, i, base_txt, s_rc, s_l, s_gbw) for i in range(N_RUNS)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
            vals = list(ex.map(run_one_mc, tasks))
        arr = np.array(vals)  # cols: pb, A, ngd, rip, fom
        if tb == "tb_ngd_cons_cascade_real":
            # Cascade pass criterion: total PB < 2.0 dB and residual delay < 0.60 ns
            yld = float(np.mean((arr[:, 0] < 2.0) & (np.abs(arr[:, 2]) < 0.60)) * 100.0)
        elif tb == "tb_ngd_cons_real":
            yld = float(np.mean((arr[:, 3] <= 10.5) & (arr[:, 2] >= 2.50)) * 100.0)
        else:
            yld = float(np.mean((arr[:, 0] <= 3.5) & (arr[:, 3] <= 12.0)) * 100.0)
        rec = dict(
            n_runs=N_RUNS,
            pb_mean=round(float(np.mean(arr[:, 0])), 3), pb_p95=round(float(np.percentile(arr[:, 0], 95)), 3),
            A_mean=round(float(np.mean(arr[:, 1])), 2),
            ngd_mean=round(float(np.mean(arr[:, 2])), 3), ngd_std=round(float(np.std(arr[:, 2])), 4),
            rip_mean=round(float(np.mean(arr[:, 3])), 2), rip_p95=round(float(np.percentile(arr[:, 3], 95)), 2),
            fom_mean=round(float(np.mean(arr[:, 4])), 4), fom_p05=round(float(np.percentile(arr[:, 4], 5)), 4),
            yield_pct=round(yld, 1),
            samples_pb=arr[:, 0].round(3).tolist(),
            samples_ngd=arr[:, 2].round(4).tolist(),
            samples_rip=arr[:, 3].round(2).tolist(),
            samples_fom=arr[:, 4].round(4).tolist(),
        )
        mc_summary[tb][gname] = rec
        print(f"[MC OK] {tb:25s} | {gname:20s} | PB={rec['pb_mean']:.2f}(p95={rec['pb_p95']:.2f}) dB | "
              f"NGD={rec['ngd_mean']:.3f}+-{rec['ngd_std']:.3f} ns | Rip={rec['rip_mean']:.1f}%(p95={rec['rip_p95']:.1f}%) | "
              f"FOM={rec['fom_mean']:.3f} | Yield={rec['yield_pct']:.1f}%")

open(os.path.join(mc_dir, "mc_yield_summary.json"), 'w').write(json.dumps(mc_summary, indent=2))
PY

echo "=== ALL 5 REAL-HARDWARE SPECTRE VERIFICATION SUITES COMPLETE ==="
