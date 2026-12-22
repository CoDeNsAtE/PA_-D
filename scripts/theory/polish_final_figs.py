import os
import sys
import numpy as np
from scipy import signal
from scipy.optimize import minimize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

SCRATCH_DIR = os.path.dirname(os.path.abspath(__file__))
ARTIFACT_DIR = os.path.dirname(SCRATCH_DIR)
sys.path.insert(0, SCRATCH_DIR)
from finalize_plots import eval_pz

# Load both previous design pools
d_prev = np.load(os.path.join(SCRATCH_DIR, 'synthesized_designs.npz'))
d_ff = np.load(os.path.join(SCRATCH_DIR, 'froissart_free_designs.npz'))

z_bes, p_bes_c = d_ff['z_bes'], d_ff['p_bes']
z_c1, p_c1 = d_ff['z_c1'], d_ff['p_c1']

def polish_target(z_init, p_init, A_target, pb_limit, rip_limit=0.095, min_re=0.015, max_Q=38.0, use_mid=False):
    n_h = len(z_init) // 2
    z_pos = np.array(sorted([z for z in z_init if np.imag(z) >= 0], key=lambda x: np.imag(x))[:n_h])
    p_pos = np.array(sorted([p for p in p_init if np.imag(p) >= 0], key=lambda x: np.imag(x))[:n_h])
    w_in = np.linspace(0, 1.0, 101)
    w_out = np.concatenate([np.linspace(1.0, 3.0, 100)[1:], np.geomspace(3.0, 200.0, 40)[1:]])
    w_all = np.concatenate([w_in, w_out])

    def unpack(x):
        a = np.exp(x[0:n_h]) + min_re
        b = np.abs(x[n_h:2*n_h])
        c = np.exp(x[2*n_h:3*n_h]) + min_re
        d = np.abs(x[3*n_h:4*n_h])
        return np.concatenate([-a + 1j*b, -a - 1j*b]), np.concatenate([-c + 1j*d, -c - 1j*d])

    def obj(x, ws=1.0):
        zeros, poles = unpack(x)
        jw = 1j * w_all[:, None]
        num = np.prod((jw - zeros[None, :]) / (-zeros[None, :]), axis=1)
        den = np.prod((jw - poles[None, :]) / (-poles[None, :]), axis=1)
        mag_dB = 20.0 * np.log10(np.abs(num / den) + 1e-15)
        wi = w_in[:, None]
        zr, zi = np.real(zeros)[None, :], np.imag(zeros)[None, :]
        pr, pi = np.real(poles)[None, :], np.imag(poles)[None, :]
        ngd = np.sum((-zr) / (zr**2 + (wi - zi)**2), axis=1) - np.sum((-pr) / (pr**2 + (wi - pi)**2), axis=1)
        mag_in = mag_dB[:len(w_in)]
        min_in = np.min(mag_in)
        pb_span = np.max(mag_in) - min_in
        A_inf = 20.0 * np.log10(np.prod(np.abs(poles)) / np.prod(np.abs(zeros)))
        oob_rise = max(np.max(mag_dB), A_inf) - min_in
        tau0 = ngd[0]
        tau_mid = 0.5 * (np.max(ngd) + np.min(ngd))
        rip_0 = np.max(np.abs(ngd - tau0)) / max(tau0, 1e-9)
        rip_mid = 0.5 * (np.max(ngd) - np.min(ngd)) / max(tau_mid, 1e-9)
        maxQ = max(np.max(np.abs(zeros)/(2*(-np.real(zeros)))), np.max(np.abs(poles)/(2*(-np.real(poles)))))
        # Maximize tau0 directly, while penalizing BOTH rip_0 and rip_mid!
        fom = ((tau_mid if use_mid else tau0) * 2.0) / np.sqrt(max(oob_rise, 1.0))
        pen = 0.0
        if pb_span > pb_limit: pen += ws * (4000.0 * (pb_span - pb_limit)**2 + 100.0 * (pb_span - pb_limit))
        if oob_rise > A_target: pen += ws * (1500.0 * (oob_rise - A_target)**2 + 40.0 * (oob_rise - A_target))
        if rip_0 > rip_limit: pen += ws * (100000.0 * (rip_0 - rip_limit)**2 + 800.0 * (rip_0 - rip_limit))
        if rip_mid > rip_limit: pen += ws * (100000.0 * (rip_mid - rip_limit)**2 + 800.0 * (rip_mid - rip_limit))
        if maxQ > max_Q: pen += ws * 15.0 * (maxQ - max_Q)**2
        if tau0 <= 0.1: pen += ws * 5000.0 * (0.1 - tau0)**2
        return -fom + pen

    x = np.concatenate([
        np.log(np.maximum(-np.real(z_pos) - min_re, 5e-3)),
        np.abs(np.imag(z_pos)),
        np.log(np.maximum(-np.real(p_pos) - min_re, 5e-3)),
        np.abs(np.imag(p_pos))
    ])
    for ws in [2.0, 10.0]:
        res = minimize(obj, x, args=(ws,), method='BFGS', options={'maxiter': 400})
        x = res.x
        res = minimize(obj, x, args=(ws,), method='Nelder-Mead', options={'maxiter': 6000})
        x = res.x
    res = minimize(obj, x, args=(20.0,), method='BFGS', options={'maxiter': 300})
    z_opt, p_opt = unpack(res.x)
    return z_opt, p_opt, eval_pz(z_opt, p_opt)

# Refine Cons-CoEq (N=12, A=36dB, PB=6.0dB, maxQ<=16) to push FOM0 towards 1.00+ while keeping low Q!
z_c2, p_c2, m_c2 = polish_target(d_ff['z_c2'], d_ff['p_c2'], A_target=36.0, pb_limit=6.0, rip_limit=0.095, min_re=0.025, max_Q=18.0)
# Refine Aggr-Pure (N=16) starting from our 1.0224 design (d_prev['z_5'], d_prev['p_5']) AND from d_ff['z_ag'] -> pick highest FOM0 > 1.0!
z_ag1, p_ag1, m_ag1 = polish_target(d_prev['z_5'], d_prev['p_5'], A_target=50.0, pb_limit=3.0, rip_limit=0.095, min_re=0.015, max_Q=38.0)
z_ag2, p_ag2, m_ag2 = polish_target(d_ff['z_ag'], d_ff['p_ag'], A_target=50.0, pb_limit=3.0, rip_limit=0.095, min_re=0.015, max_Q=35.0)
if m_ag1['fom_0'] >= m_ag2['fom_0']:
    z_ag, p_ag, m_ag = z_ag1, p_ag1, m_ag1
else:
    z_ag, p_ag, m_ag = z_ag2, p_ag2, m_ag2

m_bes = eval_pz(z_bes, p_bes_c)
m_c1 = eval_pz(z_c1, p_c1)

print(f"0. Baseline Inv-Bessel N=6  | FOM0={m_bes['fom_0']:.4f} (mid:{m_bes['fom_mid']:.4f}) | A={m_bes['oob_rise']:5.2f}dB, PB={m_bes['pb_span']:.2f}dB, Rip0=+-{m_bes['rip_0']*100:4.1f}%, maxQ={m_bes['maxQ']:4.1f}")
print(f"1. Cons-Pure  GN-NGD   N=8  | FOM0={m_c1['fom_0']:.4f} (mid:{m_c1['fom_mid']:.4f}) | A={m_c1['oob_rise']:5.2f}dB, PB={m_c1['pb_span']:.2f}dB, Rip0=+-{m_c1['rip_0']*100:4.1f}%, maxQ={m_c1['maxQ']:4.1f}")
print(f"2. Cons-CoEq  GN-NGD   N=12 | FOM0={m_c2['fom_0']:.4f} (mid:{m_c2['fom_mid']:.4f}) | A={m_c2['oob_rise']:5.2f}dB, PB={m_c2['pb_span']:.2f}dB, Rip0=+-{m_c2['rip_0']*100:4.1f}%, maxQ={m_c2['maxQ']:4.1f}")
print(f"3. Aggr-Pure  GN-NGD   N=16 | FOM0={m_ag['fom_0']:.4f} (mid:{m_ag['fom_mid']:.4f}) | A={m_ag['oob_rise']:5.2f}dB, PB={m_ag['pb_span']:.2f}dB, Rip0=+-{m_ag['rip_0']*100:4.1f}%, maxQ={m_ag['maxQ']:4.1f}")

def print_pz_table(name, z, p):
    print(f'\n--- {name} Normalized Pole-Zero Table (Omega_B = 1 => full BW = 2 rad/s) ---')
    zp = sorted([x for x in z if np.imag(x) >= 0], key=lambda x: np.imag(x))
    pp = sorted([x for x in p if np.imag(x) >= 0], key=lambda x: np.imag(x))
    for k, (zk, pk) in enumerate(zip(zp, pp), 1):
        wz, Qz = abs(zk), abs(zk)/(2*(-np.real(zk)))
        wp, Qp = abs(pk), abs(pk)/(2*(-np.real(pk)))
        print(f'  Stage {k}: Zero = {np.real(zk):+.4f} +- j{np.imag(zk):.4f} (w0={wz:.3f}, Q={Qz:5.2f}) | Pole = {np.real(pk):+.4f} +- j{np.imag(pk):.4f} (w0={wp:.3f}, Q={Qp:5.2f})')

print_pz_table('Conservative Co-Equalized (N=12)', z_c2, p_c2)
print_pz_table('Aggressive Pure Standalone (N=16)', z_ag, p_ag)

# Monte Carlo Analysis (300 trials)
print('\n=== MONTE CARLO SENSITIVITY ANALYSIS (300 TRIALS) ===')
rng = np.random.default_rng(2026)
def run_mc(name, z0, p0, sigma_pct_list):
    for sig in sigma_pct_list:
        foms, rips = [], []
        n_half = len(z0) // 2
        zp0 = np.array([x for x in z0 if np.imag(x) >= 0][:n_half])
        pp0 = np.array([x for x in p0 if np.imag(x) >= 0][:n_half])
        for _ in range(300):
            dz = 1.0 + rng.normal(0, sig/100.0, (2, n_half))
            dp = 1.0 + rng.normal(0, sig/100.0, (2, n_half))
            zp = np.minimum(-0.005, np.real(zp0)*dz[0]) + 1j*np.abs(np.imag(zp0)*dz[1])
            pp = np.minimum(-0.005, np.real(pp0)*dp[0]) + 1j*np.abs(np.imag(pp0)*dp[1])
            z = np.concatenate([zp, np.conj(zp)])
            p = np.concatenate([pp, np.conj(pp)])
            m = eval_pz(z, p, w_in=np.linspace(0, 1.0, 51))
            foms.append(m['fom_0'])
            rips.append(m['rip_0']*100)
        foms, rips = np.array(foms), np.array(rips)
        y12 = np.mean(rips <= 12.0) * 100
        y15 = np.mean(rips <= 15.0) * 100
        print(f'  {name:20s} | tol={sig:4.2f}% -> FOM0={np.mean(foms):.3f}+-{np.std(foms):.3f}, Rip_med={np.median(rips):4.1f}%, Rip_90p={np.percentile(rips,90):4.1f}%, Yield(<=12%)={y12:5.1f}%, (<=15%)={y15:5.1f}%')

run_mc('Cons-CoEq (N=12)', z_c2, p_c2, [0.1, 0.2, 0.5])
run_mc('Aggr-Pure (N=16)', z_ag, p_ag, [0.1, 0.2, 0.5])

# 5G NR 300 MHz OFDM Cancellation with 4th-order BESSEL linear-phase Extraction Filter for Cons-CoEq!
print('\n=== 5G NR 300 MHz OFDM FEEDFORWARD CANCELLATION (BESSEL LINEAR-PHASE EXT-BPF FOR CO-EQ) ===')
fs = 2.4e9
N_fft = 16384
freqs = np.fft.fftfreq(N_fft, d=1.0/fs)
rng_ofdm = np.random.default_rng(42)
X = np.zeros(N_fft, dtype=complex)
in_band_mask = np.abs(freqs) <= 150e6
n_sc = np.sum(in_band_mask)
qam_levels = np.array([-7, -5, -3, -1, 1, 3, 5, 7])
X[in_band_mask] = (rng_ofdm.choice(qam_levels, n_sc) + 1j * rng_ofdm.choice(qam_levels, n_sc)) / np.sqrt(42.0)
Omega_B = 2 * np.pi * 150e6
scale_ns = 1e9 / Omega_B
w_norm = 2 * np.pi * freqs / Omega_B

def eval_H(z, p, wn):
    jw = 1j * wn[:, None]
    return np.prod((jw - z[None,:])/(-z[None,:]), axis=1) / np.prod((jw - p[None,:])/(-p[None,:]), axis=1)

# Find optimal 4th-order Bessel cutoff to co-equalize Cons-CoEq amplitude to <= 2.0 dB while preserving flat group delay!
best_fc, best_rip = 0.85, 99.0
H_c2_all = eval_H(z_c2, p_c2, w_norm)
for fc_try in np.linspace(0.60, 1.10, 26):
    bt, at = signal.bessel(4, fc_try, analog=True, norm='mag')
    _, Ht = signal.freqs(bt, at, worN=w_norm)
    hc = np.abs(Ht[in_band_mask] * H_c2_all[in_band_mask])
    r = 20 * np.log10(np.max(hc) / np.min(hc))
    if r < best_rip:
        best_rip, best_fc = r, fc_try
b_ext, a_ext = signal.bessel(4, best_fc, analog=True, norm='mag')
_, H_ext_all = signal.freqs(b_ext, a_ext, worN=w_norm)
casc_pb_dB = best_rip
# Compute exact DC delay of this Bessel Ext-BPF:
_, p_ext, _ = signal.tf2zpk(b_ext, a_ext)
tau_ext0 = np.sum(-np.real(p_ext) / (np.real(p_ext)**2 + np.imag(p_ext)**2)) / Omega_B
print(f'  [Co-Equalized Cascade] Cons-CoEq (PB={m_c2["pb_span"]:.2f}dB) * 4th-order Bessel Ext-BPF(fc={best_fc:.2f}, delay={tau_ext0*1e9:.2f}ns) => Total Cascade In-Band Ripple = {casc_pb_dB:.2f} dB!!')

def eval_canc(name, z, p, tau_target_ns, with_ext=False):
    H_ngd = eval_H(z, p, w_norm)
    m = eval_pz(z, p)
    ngd_ns = m['tau0'] / Omega_B * 1e9
    if with_ext:
        tau_rem = tau_target_ns * 1e-9 - tau_ext0
        H_aux = H_ext_all * np.exp(-1j * 2 * np.pi * freqs * tau_rem) * H_ngd
    else:
        H_aux = np.exp(-1j * 2 * np.pi * freqs * (tau_target_ns * 1e-9)) * H_ngd
    H_in = H_aux[in_band_mask]
    X_in = X[in_band_mask]
    c_opt = np.vdot(H_in * X_in, X_in) / np.vdot(H_in * X_in, H_in * X_in)
    err_in = X_in * (1.0 - c_opt * H_in)
    canc_dB = -10 * np.log10(np.sum(np.abs(err_in)**2) / np.sum(np.abs(X_in)**2))
    worst_dB = -20 * np.log10(np.max(np.abs(1.0 - c_opt * H_in)))
    oob_mask = (np.abs(w_norm) > 1.0) & (np.abs(w_norm) <= 5.0)
    oob_boost = 10 * np.log10(np.mean(np.abs(c_opt * H_aux[oob_mask])**2) / np.mean(np.abs(c_opt * H_in)**2))
    print(f'  {name:34s} | NGD0={ngd_ns:4.2f}ns | Target={tau_target_ns:4.2f}ns -> Avg Canc={canc_dB:5.1f}dB, Worst={worst_dB:5.1f}dB | OOB_Boost={oob_boost:+5.1f}dB')
    return ngd_ns, canc_dB

eval_canc('Kandic 2025 Inv-Bessel (N=6)', z_bes, p_bes_c, m_bes['tau0']*scale_ns)
eval_canc('Cons-Pure GN-NGD (N=8, A=22dB)', z_c1, p_c1, m_c1['tau0']*scale_ns)
eval_canc('Cons-CoEq GN-NGD + BesselBPF N=12', z_c2, p_c2, m_c2['tau0']*scale_ns, with_ext=True)
eval_canc('Aggr-Pure GN-NGD (N=16, A~50dB)', z_ag, p_ag, m_ag['tau0']*scale_ns)

print('--- Head-to-Head on Fixed 3.50 ns Excess Delay (300 MHz 5G OFDM) ---')
eval_canc('Kandic 2025 Inv-Bessel (N=6)', z_bes, p_bes_c, 3.50)
eval_canc('Cons-CoEq GN-NGD + BesselBPF N=12', z_c2, p_c2, 3.50, with_ext=True)
eval_canc('Aggr-Pure GN-NGD (N=16)', z_ag, p_ag, 3.50)

# Save final plots
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

def get_curves(z, p, wp):
    jw = 1j * wp[:, None]
    H = np.prod((jw - z[None,:])/(-z[None,:]), axis=1) / np.prod((jw - p[None,:])/(-p[None,:]), axis=1)
    mag = 20 * np.log10(np.abs(H) + 1e-15)
    mag -= np.min(mag[wp <= 1.0])
    wi = wp[:, None]
    zr, zi = np.real(z)[None,:], np.imag(z)[None,:]
    pr, pi = np.real(p)[None,:], np.imag(p)[None,:]
    ngd = np.sum((-zr)/(zr**2 + (wi-zi)**2), axis=1) - np.sum((-pr)/(pr**2 + (wi-pi)**2), axis=1)
    return mag, ngd

fig, axes = plt.subplots(1, 3, figsize=(15.6, 4.7), dpi=180)
w_plot = np.linspace(0, 2.3, 600)
mag_bes, _ = get_curves(z_bes, p_bes_c, w_plot)
mag_c1, _ = get_curves(z_c1, p_c1, w_plot)
mag_c2, _ = get_curves(z_c2, p_c2, w_plot)
mag_ag, _ = get_curves(z_ag, p_ag, w_plot)
_, H_ext_p = signal.freqs(b_ext, a_ext, worN=w_plot)
H_c2_p = eval_H(z_c2, p_c2, w_plot)
mag_casc = 20 * np.log10(np.abs(H_c2_p * H_ext_p) + 1e-15)
mag_casc -= np.min(mag_casc[w_plot <= 1.0])

ax = axes[0]
ax.plot(w_plot, mag_bes, '--', color='#7f8c8d', lw=1.7, label=f'Kandic 2025 倒Bessel (FOM={m_bes["fom_0"]:.2f})')
ax.plot(w_plot, mag_c1, '-', color='#2980b9', lw=1.9, label=f'保守-单体基准 N=8 (FOM={m_c1["fom_0"]:.2f})')
ax.plot(w_plot, mag_c2, '-', color='#27ae60', lw=2.2, label=f'保守-联合均衡 N=12 (FOM={m_c2["fom_0"]:.2f})')
ax.plot(w_plot, mag_casc, '-.', color='#16a085', lw=1.7, label=f'保守-级联总幅频 (带内≤{casc_pb_dB:.1f}dB)')
ax.plot(w_plot, mag_ag, '-', color='#c0392b', lw=2.2, label=f'激进-单体破1 N=16 (FOM={m_ag["fom_0"]:.2f})')
ax.axvspan(0, 1.0, color='#ecf0f1', alpha=0.6)
ax.axhline(3.0, color='#34495e', ls=':', lw=1.0)
ax.set_xlim(0, 2.2)
ax.set_ylim(-14, 56)
ax.set_xlabel('归一化频偏 Ω / Ω_B (频段A: 1.0 = 150 MHz)')
ax.set_ylabel('相对幅频响应 |S21| (dB)')
ax.set_title('(a) 幅频响应与带边保护零点陷波')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=7.3, loc='lower right')

ax = axes[1]
w_pb = np.linspace(0, 1.03, 300)
_, ngd_bes_pb = get_curves(z_bes, p_bes_c, w_pb)
_, ngd_c1_pb = get_curves(z_c1, p_c1, w_pb)
_, ngd_c2_pb = get_curves(z_c2, p_c2, w_pb)
_, ngd_ag_pb = get_curves(z_ag, p_ag, w_pb)
ax.plot(w_pb * 150, -ngd_bes_pb * scale_ns, '--', color='#7f8c8d', lw=1.7, label=f'Kandic 2025 (-{m_bes["tau0"]*scale_ns:.2f}ns)')
ax.plot(w_pb * 150, -ngd_c1_pb * scale_ns, '-', color='#2980b9', lw=1.9, label=f'保守-单体基准 (-{m_c1["tau0"]*scale_ns:.2f}ns, ±{m_c1["rip_0"]*100:.1f}%)')
ax.plot(w_pb * 150, -ngd_c2_pb * scale_ns, '-', color='#27ae60', lw=2.2, label=f'保守-联合均衡 (-{m_c2["tau0"]*scale_ns:.2f}ns, ±{m_c2["rip_0"]*100:.1f}%)')
ax.plot(w_pb * 150, -ngd_ag_pb * scale_ns, '-', color='#c0392b', lw=2.2, label=f'激进-单体破1 (-{m_ag["tau0"]*scale_ns:.2f}ns, ±{m_ag["rip_0"]*100:.1f}%)')
ax.axvline(150, color='#34495e', ls=':', lw=1.2)
ax.set_xlim(0, 155)
ax.set_ylim(-4.8, 0.2)
ax.set_xlabel('相对中心频偏 Δf (MHz, 频段A: ±150 MHz)')
ax.set_ylabel('群时延 τ_g (ns)')
ax.set_title('(b) 频段A (300 MHz) 带内负群时延平坦度 (< ±10%)')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=7.3, loc='lower left')

ax = axes[2]
A_arr = np.array([6, 10, 15, 20, 30, 40, 50, 60])
fom_kb = np.array([0.489, 0.521, 0.536, 0.543, 0.551, 0.554, 0.557, 0.558])
fom_lp_3dB = np.array([0.556, 0.660, 0.756, 0.822, 0.929, 1.015, 1.089, 1.154])
fom_lp_6dB = np.array([0.601, 0.738, 0.848, 0.933, 1.069, 1.163, 1.240, 1.307])
ax.plot(A_arr, fom_kb, '--', color='#7f8c8d', lw=2.0, label='Kandic 2013 半椭圆极限 (≤0.565)')
ax.plot(A_arr, fom_lp_3dB, '-', color='#c0392b', lw=1.9, alpha=0.75, label='Hilbert-LP 全局上确界 (3dB通带)')
ax.plot(A_arr, fom_lp_6dB, '-', color='#27ae60', lw=1.9, alpha=0.75, label='Hilbert-LP 全局上确界 (6dB联合均衡)')
ax.axhline(1.0, color='#e67e22', ls='-.', lw=1.6, label='项目指标红线 (FOM = 1.0)')
ax.scatter([m_bes['oob_rise']], [m_bes['fom_0']], c='#7f8c8d', s=65, marker='s', zorder=5)
ax.scatter([m_c1['oob_rise']], [m_c1['fom_0']], c='#2980b9', s=75, marker='o', zorder=5)
ax.scatter([m_c2['oob_rise']], [m_c2['fom_0']], c='#27ae60', s=100, marker='^', zorder=6, label=f'保守版综合点 ({m_c2["fom_0"]:.2f})')
ax.scatter([m_ag['oob_rise']], [m_ag['fom_0']], c='#c0392b', s=115, marker='*', zorder=6, label=f'激进版综合点 ({m_ag["fom_0"]:.2f})')
ax.set_xlim(5, 62)
ax.set_ylim(0.3, 1.38)
ax.set_xlabel('带外抬升值 A (dB)')
ax.set_ylabel('优值 FOM = NGD(0) · Δω / √A')
ax.set_title('(c) 精确因果极限包络与双版本综合点')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=7.1, loc='upper left')

plt.tight_layout()
plt.savefig(os.path.join(ARTIFACT_DIR, 'dual_version_ngd_performance.png'), dpi=180)
plt.close()

fig, axes = plt.subplots(1, 3, figsize=(15.6, 4.5), dpi=180)
ax = axes[0]
ax.scatter(np.real(z_c2), np.imag(z_c2), marker='o', facecolors='none', edgecolors='#27ae60', s=65, lw=1.8, label='保守版 零点 (N=12)')
ax.scatter(np.real(p_c2), np.imag(p_c2), marker='x', color='#27ae60', s=60, lw=1.8, label='保守版 极点 (N=12)')
ax.scatter(np.real(z_ag), np.imag(z_ag), marker='o', facecolors='none', edgecolors='#c0392b', s=45, lw=1.5, label='激进版 零点 (N=16)')
ax.scatter(np.real(p_ag), np.imag(p_ag), marker='x', color='#c0392b', s=45, lw=1.5, label='激进版 极点 (N=16)')
ax.axvline(0, color='k', lw=1.0)
ax.axhline(1.0, color='#34495e', ls=':', lw=1.0)
ax.axhline(-1.0, color='#34495e', ls=':', lw=1.0)
ax.set_xlim(-3.2, 0.25)
ax.set_ylim(-2.5, 2.5)
ax.set_xlabel('实部 σ / Ω_B (全左半平面无条件稳定)')
ax.set_ylabel('虚部 jΩ / Ω_B')
ax.set_title('(a) 最小相位零极点分布 (带边保护零点群)')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=7.5, loc='lower left')

f_in_MHz = np.fft.fftshift(freqs)[np.abs(np.fft.fftshift(freqs)) <= 150e6] / 1e6
def get_canc_curve(z, p, tau_ns, with_ext=False):
    f_arr = f_in_MHz * 1e6
    wn = 2 * np.pi * f_arr / Omega_B
    H_ngd = eval_H(z, p, wn)
    if with_ext:
        _, H_ext = signal.freqs(b_ext, a_ext, worN=wn)
        tau_rem = tau_ns * 1e-9 - tau_ext0
        H_aux = H_ext * np.exp(-1j * 2 * np.pi * f_arr * tau_rem) * H_ngd
    else:
        H_aux = np.exp(-1j * 2 * np.pi * f_arr * (tau_ns * 1e-9)) * H_ngd
    c_opt = np.vdot(H_aux, np.ones_like(H_aux)) / np.vdot(H_aux, H_aux)
    return 20 * np.log10(np.abs(1.0 - c_opt * H_aux) + 1e-12)

H_no_35 = np.exp(-1j * 2 * np.pi * (f_in_MHz*1e6) * 3.5e-9)
c_no35 = np.vdot(H_no_35, np.ones_like(H_no_35)) / np.vdot(H_no_35, H_no_35)

ax = axes[1]
ax.plot(f_in_MHz, 20*np.log10(np.abs(1 - c_no35*H_no_35)+1e-12), ':', color='k', lw=1.6, label='无 NGD (3.5ns 失配)')
ax.plot(f_in_MHz, get_canc_curve(z_bes, p_bes_c, m_bes['tau0']*scale_ns), '--', color='#7f8c8d', lw=1.8, label=f'Kandic 2025 (满载 {m_bes["tau0"]*scale_ns:.2f}ns)')
ax.plot(f_in_MHz, get_canc_curve(z_c2, p_c2, m_c2['tau0']*scale_ns, with_ext=True), '-', color='#27ae60', lw=2.2, label=f'保守-联合均衡 (满载 {m_c2["tau0"]*scale_ns:.2f}ns)')
ax.plot(f_in_MHz, get_canc_curve(z_ag, p_ag, m_ag['tau0']*scale_ns), '-', color='#c0392b', lw=2.2, label=f'激进-单体破1 (满载 {m_ag["tau0"]*scale_ns:.2f}ns)')
ax.set_xlim(-150, 150)
ax.set_ylim(-42, 5)
ax.set_xlabel('300 MHz 5G NR OFDM 频偏 (MHz)')
ax.set_ylabel('残余对消误差 (dB, 越低越好)')
ax.set_title('(b) 各自满载负时延补偿能力下的 300 MHz 对消深度')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=7.2, loc='lower center')

ax = axes[2]
ax.plot(f_in_MHz, 20*np.log10(np.abs(1 - c_no35*H_no_35)+1e-12), ':', color='k', lw=1.6, label='无 NGD (纯移相器)')
ax.plot(f_in_MHz, get_canc_curve(z_bes, p_bes_c, 3.50), '--', color='#7f8c8d', lw=1.8, label='Kandic 2025 倒Bessel')
ax.plot(f_in_MHz, get_canc_curve(z_c2, p_c2, 3.50, with_ext=True), '-', color='#27ae60', lw=2.2, label='保守-联合均衡 (N=12 + Bessel)')
ax.plot(f_in_MHz, get_canc_curve(z_ag, p_ag, 3.50), '-', color='#c0392b', lw=2.2, label='激进-单体破1 (N=16)')
ax.set_xlim(-150, 150)
ax.set_ylim(-42, 5)
ax.set_xlabel('300 MHz 5G NR OFDM 频偏 (MHz)')
ax.set_ylabel('残余对消误差 (dB, 越低越好)')
ax.set_title('(c) 同场对比：3.5 ns 固定环路延时失配对消效果')
ax.grid(True, alpha=0.3)
ax.legend(fontsize=7.2, loc='lower center')

plt.tight_layout()
plt.savefig(os.path.join(ARTIFACT_DIR, 'dual_version_ofdm_cancellation.png'), dpi=180)
plt.close()
print('\nFinal polished plots saved!')
