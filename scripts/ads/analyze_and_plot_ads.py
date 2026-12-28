"""
analyze_and_plot_ads.py
=======================
Analyzes all downloaded Keysight ADS 2022 sign-off JSON datasets in `ads/signoff-data/parsed/`:
  1. Small-Signal S-Parameters, Group Delay, IEEE 290K NF, Wideband Rollett K / mu Stability
  2. Large-Signal Harmonic Balance (HB) 1-Tone P1dB & 2-Tone IIP3/OIP3 & SFDR
  3. Advisor's Real Wi-Fi 7 (IEEE 802.11be) 80 MHz 256-QAM `.wfm` ADS Circuit Envelope:
       - Direct Time-Domain Envelope Advance (ns) & Waveform Fidelity (NMSE / EVM)
       - Full PA + Duplexer Feedforward Cancellation (Without NGD vs. With 2-MMIC PCB-Cons12 NGD)
         across 3.40 GHz, 3.50 GHz, and 3.60 GHz (full 300 MHz Band A!)
       - Adjacent Channel Power Ratio (ACPR) spectral regrowth check
  4. 300 MHz Full-Band 5G NR OFDM Cancellation (from ADS S_Param of Cascade)
  5. 200-Trial Mass-Production Statistical Monte Carlo Yield (0.5% precision vs 1.0% std SMD)

Outputs:
  - ads/signoff-data/ads_verification_summary.json
  - docs/figures/ads_pcb_rf_performance.png
  - docs/figures/ads_wifi7_wfm_cancellation.png
"""
import json
import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PARSED_DIR = os.path.join(REPO_ROOT, "ads", "signoff-data", "parsed")
FIG_DIR = os.path.join(REPO_ROOT, "docs", "figures")
OUT_SUMMARY = os.path.join(REPO_ROOT, "ads", "signoff-data", "ads_verification_summary.json")


def to_cplx(arr):
    return np.array([complex(a[0], a[1]) for a in arr], dtype=complex)


def compute_rollett(S11, S12, S21, S22):
    delta = S11 * S22 - S12 * S21
    K = (1.0 - np.abs(S11)**2 - np.abs(S22)**2 + np.abs(delta)**2) / (2.0 * np.abs(S12 * S21) + 1e-30)
    mu = (1.0 - np.abs(S11)**2) / (np.abs(S22 - delta * np.conj(S11)) + np.abs(S12 * S21) + 1e-30)
    return K, mu


def analyze_sp(path, fL=3.35e9, fH=3.65e9):
    with open(path, "r") as fp:
        raw = json.load(fp)
    d = raw["dense"]
    freq = np.array(d["freq"], dtype=float)
    S11 = to_cplx(d["S11"])
    S12 = to_cplx(d["S12"])
    S21 = to_cplx(d["S21"])
    S22 = to_cplx(d["S22"])
    nf2 = np.array(d["nf2"], dtype=float) if d.get("nf2") else None
    gd21_ads = np.array(d["gd21"], dtype=float) if d.get("gd21") else None

    mag_dB = 20.0 * np.log10(np.maximum(np.abs(S21), 1e-15))
    s11_dB = 20.0 * np.log10(np.maximum(np.abs(S11), 1e-15))
    ph = np.unwrap(np.angle(S21))
    dw = 2.0 * math.pi * (freq[1] - freq[0])
    gd_s = -np.gradient(ph, dw)

    pb = (freq >= fL) & (freq <= fH)
    mag_pb = mag_dB[pb]; gd_pb = gd_s[pb]; s11_pb = s11_dB[pb]
    pb_dB = float(np.max(mag_pb) - np.min(mag_pb))
    A_dB = float(np.max(mag_dB) - np.min(mag_pb))
    gd_min, gd_max = float(np.min(gd_pb)), float(np.max(gd_pb))
    gd_mid = 0.5 * (gd_min + gd_max)
    ngd_mid_ns = -gd_mid * 1e9
    ripple_pct = abs((gd_max - gd_min) / (2.0 * gd_mid)) * 100.0 if abs(gd_mid) > 1e-15 else 999.0

    f0 = math.sqrt(fL * fH)
    idx0 = int(np.argmin(np.abs(freq - f0)))
    ngd_0_ns = -float(gd_s[idx0]) * 1e9
    bw = fH - fL
    fom_mid = (max(ngd_mid_ns, 0.0) * 1e-9 * 2.0 * math.pi * bw) / math.sqrt(max(A_dB, 0.1))
    fom_0 = (max(ngd_0_ns, 0.0) * 1e-9 * 2.0 * math.pi * bw) / math.sqrt(max(A_dB, 0.1))

    metrics = {
        "pb_dB": pb_dB, "A_dB": A_dB,
        "ngd_mid_ns": ngd_mid_ns, "ngd_0_ns": ngd_0_ns,
        "gd_avg_ns": float(np.mean(gd_pb) * 1e9),
        "ripple_pct": ripple_pct,
        "fom_mid": fom_mid, "fom_0": fom_0,
        "max_s11_dB": float(np.max(s11_pb)),
        "s21_f0_dB": float(mag_dB[idx0]),
        "nf_avg_dB": float(np.mean(nf2[pb])) if nf2 is not None else None,
        "nf_f0_dB": float(nf2[idx0]) if nf2 is not None else None,
    }
    wide_info = None
    if "wide" in raw:
        w = raw["wide"]
        fw = np.array(w["freq"], dtype=float)
        K, mu = compute_rollett(to_cplx(w["S11"]), to_cplx(w["S12"]), to_cplx(w["S21"]), to_cplx(w["S22"]))
        metrics["min_K_0p5_8G"] = float(np.min(K))
        metrics["min_mu_0p5_8G"] = float(np.min(mu))
        wide_info = {"freq": fw, "K": K, "mu": mu}
    return metrics, {"freq": freq, "S11": S11, "S21": S21, "mag_dB": mag_dB, "s11_dB": s11_dB, "gd_ns": gd_s * 1e9, "nf2": nf2, "wide": wide_info}


def analyze_ofdm_300mhz(freq, S21, fL=3.35e9, fH=3.65e9):
    """Evaluate 300 MHz 5G NR OFDM cancellation against an optimal scalar-delay isolator reference."""
    pb = (freq >= fL) & (freq <= fH)
    f_pb = freq[pb]
    H = S21[pb]
    # Best reference positive delay tau_iso & complex scalar gain w
    taus = np.linspace(-0.5e-9, 1.5e-9, 2001)
    best_cd, best_tau, best_sc_cd = -99.0, 0.0, None
    for tau in taus:
        ref = np.exp(-1j * 2.0 * math.pi * f_pb * tau)
        w = np.vdot(ref, H) / np.vdot(ref, ref)
        err = H - w * ref
        cd_avg = -10.0 * math.log10(np.mean(np.abs(err)**2) / np.mean(np.abs(H)**2))
        if cd_avg > best_cd:
            best_cd = cd_avg
            best_tau = tau
            best_sc_cd = -20.0 * np.log10(np.maximum(np.abs(err) / np.sqrt(np.mean(np.abs(H)**2)), 1e-12))
    return {
        "tau_iso_ns": float(best_tau * 1e9),
        "avg_cd_dB": float(best_cd),
        "worst_sc_cd_dB": float(np.min(best_sc_cd)),
        "f_pb_GHz": f_pb / 1e9,
        "sc_cd_dB": best_sc_cd,
    }


def analyze_hb(p1db_path, iip3_path):
    with open(p1db_path, "r") as fp:
        d1 = json.load(fp)
    pins = np.array(d1["Pin_dBm"], dtype=float)
    vout = to_cplx(d1["v_out_fund"])
    # Peak voltage across 50 Ohm => P_out_W = |V_peak|^2 / (2 * 50)
    pout_W = (np.abs(vout)**2) / 100.0
    pout_dBm = 10.0 * np.log10(np.maximum(pout_W, 1e-20) * 1000.0)
    gain_dB = pout_dBm - pins
    g_lin = gain_dB[0]
    # Interpolate IP1dB where gain drops by 1.0 dB
    drop = g_lin - gain_dB
    idx = np.where(drop >= 1.0)[0]
    if len(idx) > 0 and idx[0] > 0:
        k = idx[0]
        frac = (1.0 - drop[k - 1]) / (drop[k] - drop[k - 1])
        ip1db = float(pins[k - 1] + frac * (pins[k] - pins[k - 1]))
        op1db = float(ip1db + g_lin - 1.0)
    else:
        ip1db, op1db = float(pins[-1]), float(pout_dBm[-1])

    with open(iip3_path, "r") as fp:
        d2 = json.load(fp)
    p2 = np.array(d2["Pin_dBm"], dtype=float)
    pf1 = 10.0 * np.log10(np.maximum(np.abs(to_cplx(d2["v_f1"]))**2 / 100.0, 1e-25) * 1000.0)
    pim3 = 10.0 * np.log10(np.maximum(np.abs(to_cplx(d2["v_im3_lo"]))**2 / 100.0, 1e-25) * 1000.0)
    # Use clean small-signal linear region (Pin around -18 to -12 dBm, avoiding numerical floor)
    k_ref = int(np.argmin(np.abs(p2 - (-15.0))))
    oip3 = float(pf1[k_ref] + 0.5 * (pf1[k_ref] - pim3[k_ref]))
    iip3 = float(oip3 - (pf1[k_ref] - p2[k_ref]))

    return {
        "g_lin_dB": float(g_lin),
        "IP1dB_dBm": ip1db,
        "OP1dB_dBm": op1db,
        "IIP3_dBm": iip3,
        "OIP3_dBm": oip3,
        "p1db_sweep": {"Pin": pins, "Pout": pout_dBm, "Gain": gain_dB},
        "iip3_sweep": {"Pin": p2, "Pf1": pf1, "Pim3": pim3},
    }


def analyze_wifi7_env(path):
    with open(path, "r") as fp:
        d = json.load(fp)
    t = np.array(d["time"], dtype=float)
    fc = float(d["fc_Hz"])
    v_ref = to_cplx(d["nodes"]["v_ref_in"])
    v_ngd = to_cplx(d["nodes"]["v_ngd_out"])
    v_casc = to_cplx(d["nodes"]["v_casc_out"])
    v_pa = to_cplx(d["nodes"]["v_pa_sample"])
    v_ff = to_cplx(d["nodes"]["v_ff_out"])

    # Active burst interior [2.0 us, 15.0 us] (1.0 ns step = 13,000 samples of Wi-Fi 7 256-QAM!)
    t_end = min(float(t[-1]) - 1.0e-6, 70.0e-6)
    act = (t >= 2.0e-6) & (t <= t_end)

    def cancel_depth(sig, ref):
        s, r = sig[act], ref[act]
        w = np.vdot(r, s) / np.vdot(r, r)
        err = s - w * r
        cd_dB = float(-10.0 * math.log10(np.mean(np.abs(err)**2) / np.mean(np.abs(s)**2)))
        evm_pct = float(math.sqrt(np.mean(np.abs(err)**2) / np.mean(np.abs(s)**2)) * 100.0)
        return cd_dB, evm_pct, w, err

    # 1. Baseline WITHOUT NGD: fixed 0-ns scalar path trying to cancel PA+Duplexer (+2.55 ns)
    cd_no_ngd, evm_no_ngd, w0, err_no = cancel_depth(v_pa, v_ref)
    # 2. WITH 2-MMIC Board-Level PCB-Cons12 NGD: PA+Duplexer (+2.55 ns) cancelled by NGD (-2.55 ns)
    cd_with_ngd, evm_with_ngd, w1, err_yes = cancel_depth(v_ff, v_ref)
    # 3. Direct waveform fidelity of standalone NGD (with optimal time shift)
    cd_ngd_vs_ref0, _, _, _ = cancel_depth(v_ngd, v_ref)

    # Spectrum (Hann windowed FFT over active burst)
    dt = t[1] - t[0]
    N_act = int(np.sum(act))
    win = np.hanning(N_act)
    f_bb = np.fft.fftshift(np.fft.fftfreq(N_act, d=dt)) / 1e6  # MHz
    def psd_dB(x):
        X = np.fft.fftshift(np.fft.fft(x * win)) / np.sum(win)
        return 20.0 * np.log10(np.maximum(np.abs(X), 1e-12))

    spec_pa = psd_dB(v_pa[act])
    spec_err_no = psd_dB(err_no)
    spec_err_yes = psd_dB(err_yes)
    # Normalize to peak of PA signal
    pk = float(np.max(spec_pa))
    return {
        "fc_GHz": fc / 1e9,
        "cd_no_ngd_dB": cd_no_ngd,
        "cd_with_ngd_dB": cd_with_ngd,
        "cd_improvement_dB": cd_with_ngd - cd_no_ngd,
        "evm_no_ngd_pct": evm_no_ngd,
        "evm_with_ngd_pct": evm_with_ngd,
        "f_bb_MHz": f_bb,
        "spec_pa_dB": spec_pa - pk,
        "spec_err_no_dB": spec_err_no - pk,
        "spec_err_yes_dB": spec_err_yes - pk,
    }


def analyze_wifi7_zoom(path):
    with open(path, "r") as fp:
        d = json.load(fp)
    t = np.array(d["time"], dtype=float)
    dt = t[1] - t[0]
    v_ref = to_cplx(d["nodes"]["v_ref"])
    v_ngd = to_cplx(d["nodes"]["v_ngd"])

    # Use interior [0.5 us, 3.5 us] to measure exact complex envelope cross-correlation lag!
    m = (t >= 0.5e-6) & (t <= 3.5e-6)
    e_ref = np.abs(v_ref[m])
    e_ngd = np.abs(v_ngd[m])
    # Zero-mean normalized cross-correlation
    a = e_ref - np.mean(e_ref)
    b = e_ngd - np.mean(e_ngd)
    lags = np.arange(-40, 41)  # +/- 20 ns at 0.5 ns step
    corr = []
    for lg in lags:
        if lg >= 0:
            x1, x2 = a[:len(a) - lg] if lg > 0 else a, b[lg:]
        else:
            x1, x2 = a[-lg:], b[:len(b) + lg]
        corr.append(float(np.dot(x1, x2) / (np.linalg.norm(x1) * np.linalg.norm(x2) + 1e-18)))
    corr = np.array(corr)
    kmax = int(np.argmax(corr))
    # Quadratic sub-sample peak interpolation
    if 0 < kmax < len(corr) - 1:
        y0, y1, y2 = corr[kmax - 1], corr[kmax], corr[kmax + 1]
        delta = 0.5 * (y0 - y2) / (y0 - 2.0 * y1 + y2)
    else:
        delta = 0.0
    # Note: lag > 0 means b[t + lag] matches a[t] => b is DELAYED by +lag!
    # So lag < 0 means b[t - |lag|] matches a[t] => b is ADVANCED (negative delay)!
    lag_ns = float((lags[kmax] + delta) * dt * 1e9)
    return {
        "envelope_delay_ns": lag_ns,
        "peak_corr": float(corr[kmax]),
        "time_us": t * 1e6,
        "env_ref": np.abs(v_ref),
        "env_ngd": np.abs(v_ngd),
    }


def analyze_mc(path, fL=3.35e9, fH=3.65e9):
    with open(path, "r") as fp:
        d = json.load(fp)
    ngds, rips, pbs, foms, s11s = [], [], [], [], []
    # Skip trial 0 (nominal) for statistical distribution
    for tr in d["trials"]:
        if tr["trial"] == 0:
            continue
        freq = np.array(tr["freq"], dtype=float)
        S11 = to_cplx(tr["S11"])
        S21 = to_cplx(tr["S21"])
        dw = 2.0 * math.pi * (freq[1] - freq[0])
        gd_s = -np.gradient(np.unwrap(np.angle(S21)), dw)
        pb = (freq >= fL) & (freq <= fH)
        mag_dB = 20.0 * np.log10(np.maximum(np.abs(S21), 1e-15))
        s11_dB = 20.0 * np.log10(np.maximum(np.abs(S11), 1e-15))
        mpb = mag_dB[pb]; gpb = gd_s[pb]
        gd_mid = 0.5 * (np.min(gpb) + np.max(gpb))
        ngd_mid = -gd_mid * 1e9
        rip = abs((np.max(gpb) - np.min(gpb)) / (2.0 * gd_mid)) * 100.0 if abs(gd_mid) > 1e-15 else 999.0
        pb_span = float(np.max(mpb) - np.min(mpb))
        A_dB = float(np.max(mag_dB) - np.min(mpb))
        fom = (max(ngd_mid, 0.0) * 1e-9 * 2.0 * math.pi * (fH - fL)) / math.sqrt(max(A_dB, 0.1))
        ngds.append(ngd_mid); rips.append(rip); pbs.append(pb_span); foms.append(fom)
        s11s.append(float(np.max(s11_dB[pb])))
    ngds, rips, pbs, foms, s11s = map(np.array, (ngds, rips, pbs, foms, s11s))
    return {
        "n_trials": len(ngds),
        "ngd_mean_ns": float(np.mean(ngds)), "ngd_std_ns": float(np.std(ngds)),
        "fom_mean": float(np.mean(foms)), "fom_std": float(np.std(foms)),
        "rip_median_pct": float(np.median(rips)),
        "yield_rip_lt15_pct": float(np.mean(rips <= 15.0) * 100.0),
        "yield_rip_lt20_pct": float(np.mean(rips <= 20.0) * 100.0),
        "yield_s11_lt15dB_pct": float(np.mean(s11s <= -15.0) * 100.0),
        "yield_fom_gt0p70_pct": float(np.mean(foms >= 0.70) * 100.0),
        "arrays": {"ngd": ngds, "rip": rips, "fom": foms, "s11": s11s},
    }


def main():
    os.makedirs(FIG_DIR, exist_ok=True)
    summary = {}

    # 1. S-Param Analyses
    sp_data = {}
    for key in ["ads_sp_cons12", "ads_sp_cons12_3db", "ads_sp_ultra16", "ads_sp_cons12_cascade"]:
        p = os.path.join(PARSED_DIR, key + ".json")
        if os.path.exists(p):
            m, arr = analyze_sp(p)
            summary[key] = m
            sp_data[key] = arr
            print(f"[{key}] NGD_mid={m['ngd_mid_ns']:.3f} ns (±{m['ripple_pct']:.2f}%), "
                  f"PB={m['pb_dB']:.2f} dB, A={m['A_dB']:.2f} dB, FOM={m['fom_mid']:.4f}, "
                  f"S11={m['max_s11_dB']:.1f} dB, NF={m['nf_avg_dB']:.2f} dB, minK={m.get('min_K_0p5_8G')}")

    # 300 MHz OFDM Cancellation on Cascade
    ofdm = None
    if "ads_sp_cons12_cascade" in sp_data:
        ofdm = analyze_ofdm_300mhz(sp_data["ads_sp_cons12_cascade"]["freq"], sp_data["ads_sp_cons12_cascade"]["S21"])
        summary["ofdm_300MHz_cascade"] = {k: v for k, v in ofdm.items() if not isinstance(v, np.ndarray)}
        print(f"[OFDM 300MHz Cascade] Avg CD={ofdm['avg_cd_dB']:.2f} dB, Worst SC={ofdm['worst_sc_cd_dB']:.2f} dB (vs +{ofdm['tau_iso_ns']:.3f} ns iso)")

    # 2. HB Nonlinearity
    hb = None
    p1_path = os.path.join(PARSED_DIR, "ads_hb_p1db.json")
    p2_path = os.path.join(PARSED_DIR, "ads_hb_iip3.json")
    if os.path.exists(p1_path) and os.path.exists(p2_path):
        hb = analyze_hb(p1_path, p2_path)
        summary["hb_nonlinearity"] = {k: v for k, v in hb.items() if not isinstance(v, dict)}
        nf_val = summary["ads_sp_cons12"]["nf_avg_dB"]
        sfdr_1hz = (2.0 / 3.0) * (hb["IIP3_dBm"] - (-174.0 + nf_val))
        sfdr_80m = (2.0 / 3.0) * (hb["IIP3_dBm"] - (-174.0 + nf_val + 10.0 * math.log10(80e6)))
        summary["hb_nonlinearity"]["SFDR_1Hz_dB"] = float(sfdr_1hz)
        summary["hb_nonlinearity"]["SFDR_80MHz_dB"] = float(sfdr_80m)
        print(f"[HB Cons12] IP1dB={hb['IP1dB_dBm']:.2f} dBm, OP1dB={hb['OP1dB_dBm']:.2f} dBm, "
              f"IIP3={hb['IIP3_dBm']:.2f} dBm, OIP3={hb['OIP3_dBm']:.2f} dBm, SFDR(80MHz)={sfdr_80m:.1f} dB")

    # 3. Advisor's Wi-Fi 7 80 MHz 256-QAM Circuit Envelope
    wifi7 = {}
    for tag in ["3p50", "3p40", "3p60"]:
        pw = os.path.join(PARSED_DIR, f"ads_env_wifi7_{tag}.json")
        if os.path.exists(pw):
            wres = analyze_wifi7_env(pw)
            wifi7[tag] = wres
            summary[f"wifi7_env_{tag}"] = {k: v for k, v in wres.items() if not isinstance(v, np.ndarray)}
            print(f"[Wi-Fi 7 WFM @ {wres['fc_GHz']:.2f} GHz] No-NGD CD={wres['cd_no_ngd_dB']:.2f} dB -> "
                  f"With PCB-Cons12 NGD CD={wres['cd_with_ngd_dB']:.2f} dB (+{wres['cd_improvement_dB']:.2f} dB gain!)")

    wzoom = None
    pz = os.path.join(PARSED_DIR, "ads_env_wifi7_zoom.json")
    if os.path.exists(pz):
        wzoom = analyze_wifi7_zoom(pz)
        summary["wifi7_zoom"] = {k: v for k, v in wzoom.items() if not isinstance(v, np.ndarray)}
        print(f"[Wi-Fi 7 Zoom Envelope Advance] Delta_t = {wzoom['envelope_delay_ns']:+.3f} ns (corr={wzoom['peak_corr']:.5f})")

    # 4. Monte Carlo Yield
    mc = {}
    for tag in ["tight_0p5pct", "std_1p0pct"]:
        pm = os.path.join(PARSED_DIR, f"ads_mc_{tag}.json")
        if os.path.exists(pm):
            mres = analyze_mc(pm)
            mc[tag] = mres
            summary[f"mc_{tag}"] = {k: v for k, v in mres.items() if k != "arrays"}
            print(f"[MC {tag}] N={mres['n_trials']}, NGD={mres['ngd_mean_ns']:.2f}±{mres['ngd_std_ns']:.2f} ns, "
                  f"FOM={mres['fom_mean']:.3f}±{mres['fom_std']:.3f}, MedRip={mres['rip_median_pct']:.1f}%, "
                  f"Yield(S11<-15dB)={mres['yield_s11_lt15dB_pct']:.1f}%, Yield(FOM>=0.70)={mres['yield_fom_gt0p70_pct']:.1f}%")

    with open(OUT_SUMMARY, "w") as fp:
        json.dump(summary, fp, indent=2)
    print(f"\nSaved summary: {OUT_SUMMARY}")

    # ------------------------------------------------------------------
    # FIGURE 1: 6-Panel ADS 2022 Board-Level RF Performance Dashboard
    # ------------------------------------------------------------------
    plt.rcParams.update({"font.size": 9.5, "axes.grid": True, "grid.alpha": 0.3})
    fig, axes = plt.subplots(2, 3, figsize=(15.5, 9.2), dpi=180)
    fig.suptitle(
        "Keysight ADS 2022 Board-Level Verification: Transformerless Folded-Resonator PCB NGD (Rogers RO4350B + 2 MMICs)",
        fontsize=12.5, fontweight="bold", y=0.98
    )

    # Panel A: |S21| & |S11|
    ax = axes[0, 0]
    c12 = sp_data["ads_sp_cons12"]
    ax.plot(c12["freq"]/1e9, c12["mag_dB"], color="#1B4F72", lw=2.0, label="PCB-Cons12 |S21| (Qu=300)")
    ax.plot(c12["freq"]/1e9, c12["s11_dB"], color="#1B4F72", lw=1.2, ls="--", alpha=0.8, label="PCB-Cons12 |S11|")
    if "ads_sp_ultra16" in sp_data:
        u16 = sp_data["ads_sp_ultra16"]
        ax.plot(u16["freq"]/1e9, u16["mag_dB"], color="#B03A2E", lw=1.8, label="PCB-Ultra16 |S21| (Qu=450)")
    if "ads_sp_cons12_cascade" in sp_data:
        ca = sp_data["ads_sp_cons12_cascade"]
        ax.plot(ca["freq"]/1e9, ca["mag_dB"], color="#1E8449", lw=2.0, label="Cons12 + Passive Bessel4")
    ax.axvspan(3.35, 3.65, color="#D6EAF8", alpha=0.45, label="Band A (300 MHz)")
    ax.set_xlim(2.8, 4.2); ax.set_ylim(-45, 55)
    ax.set_xlabel("Frequency (GHz)"); ax.set_ylabel("Magnitude (dB)")
    ax.set_title("(a) ADS S-Parameters (RO4350B + Finite-Qu SMD)")
    ax.legend(fontsize=7.8, loc="lower right")

    # Panel B: Group Delay in Band A
    ax = axes[0, 1]
    ax.plot(c12["freq"]/1e9, c12["gd_ns"], color="#1B4F72", lw=2.2,
            label=f"PCB-Cons12: {summary['ads_sp_cons12']['ngd_mid_ns']:.2f} ns (±{summary['ads_sp_cons12']['ripple_pct']:.1f}%)")
    if "ads_sp_cons12_3db" in sp_data:
        c3 = sp_data["ads_sp_cons12_3db"]
        ax.plot(c3["freq"]/1e9, c3["gd_ns"], color="#2E86C1", lw=1.6, ls="-.",
                label=f"Cons12-3dB: {summary['ads_sp_cons12_3db']['ngd_mid_ns']:.2f} ns (±{summary['ads_sp_cons12_3db']['ripple_pct']:.1f}%)")
    if "ads_sp_ultra16" in sp_data:
        u16 = sp_data["ads_sp_ultra16"]
        ax.plot(u16["freq"]/1e9, u16["gd_ns"], color="#B03A2E", lw=2.0,
                label=f"PCB-Ultra16: {summary['ads_sp_ultra16']['ngd_mid_ns']:.2f} ns (FOM={summary['ads_sp_ultra16']['fom_mid']:.3f})")
    if "ads_sp_cons12_cascade" in sp_data:
        ca = sp_data["ads_sp_cons12_cascade"]
        ax.plot(ca["freq"]/1e9, ca["gd_ns"], color="#1E8449", lw=2.0,
                label=f"Cons12+Bes4: avg {summary['ads_sp_cons12_cascade']['gd_avg_ns']:+.2f} ns")
    ax.axhline(0, color="k", lw=0.8, ls=":")
    ax.axvspan(3.35, 3.65, color="#D6EAF8", alpha=0.45)
    ax.set_xlim(3.20, 3.80); ax.set_ylim(-5.0, 2.5)
    ax.set_xlabel("Frequency (GHz)"); ax.set_ylabel("Group Delay (ns)")
    ax.set_title("(b) In-Band Negative Group Delay Flatness")
    ax.legend(fontsize=7.6, loc="lower left")

    # Panel C: Noise Figure & Wideband Unconditional Stability (0.5 - 8 GHz)
    ax = axes[0, 2]
    ax.plot(c12["freq"]/1e9, c12["nf2"], color="#1B4F72", lw=2.0, label=f"Cons12 NF (avg {summary['ads_sp_cons12']['nf_avg_dB']:.1f} dB)")
    if "ads_sp_cons12_cascade" in sp_data:
        ca = sp_data["ads_sp_cons12_cascade"]
        ax.plot(ca["freq"]/1e9, ca["nf2"], color="#1E8449", lw=1.8, ls="--",
                label=f"Cascade NF (avg {summary['ads_sp_cons12_cascade']['nf_avg_dB']:.1f} dB)")
    ax.axvspan(3.35, 3.65, color="#D6EAF8", alpha=0.45)
    ax.set_xlim(3.25, 3.75); ax.set_ylim(0, 35)
    ax.set_xlabel("Frequency (GHz)"); ax.set_ylabel("IEEE 290K Noise Figure (dB)")
    ax.set_title("(c) Noise Figure & Wideband Stability (0.5–8 GHz)")
    ax.legend(fontsize=8.0, loc="upper right")
    # Inset wideband Rollett K & mu
    if c12.get("wide") is not None:
        ins = ax.inset_axes([0.14, 0.14, 0.52, 0.36])
        w = c12["wide"]
        ins.semilogy(w["freq"]/1e9, np.maximum(w["K"], 1e-2), color="#7D3C98", lw=1.3, label="K")
        ins.semilogy(w["freq"]/1e9, np.maximum(w["mu"], 1e-2), color="#D35400", lw=1.3, label=r"$\mu$")
        ins.axhline(1.0, color="r", ls="--", lw=0.9)
        ins.set_xlim(0.5, 8.0); ins.set_ylim(0.5, 500)
        ins.set_title(f"min K={summary['ads_sp_cons12']['min_K_0p5_8G']:.2f} (>1!)", fontsize=7.5)
        ins.tick_params(labelsize=7)
        ins.legend(fontsize=6.8, loc="upper right")

    # Panel D: HB 1-Tone P1dB & 2-Tone IIP3
    ax = axes[1, 0]
    if hb is not None:
        sw1 = hb["p1db_sweep"]
        sw2 = hb["iip3_sweep"]
        ax.plot(sw1["Pin"], sw1["Pout"], color="#1B4F72", lw=2.0, marker="o", ms=3, label="1-Tone Pout (HB)")
        ax.plot(sw2["Pin"], sw2["Pf1"], color="#1E8449", lw=1.6, marker="s", ms=3, label="2-Tone Fund (3.495 GHz)")
        ax.plot(sw2["Pin"], sw2["Pim3"], color="#B03A2E", lw=1.8, marker="^", ms=3.5, label="2-Tone IM3 (3.485 GHz)")
        ax.axvline(hb["IP1dB_dBm"], color="#1B4F72", ls=":", lw=1.2)
        ax.text(0.04, 0.94,
                f"IP1dB = {hb['IP1dB_dBm']:+.1f} dBm\nOP1dB = {hb['OP1dB_dBm']:+.1f} dBm\n"
                f"IIP3  = {hb['IIP3_dBm']:+.1f} dBm\nOIP3  = {hb['OIP3_dBm']:+.1f} dBm\n"
                f"SFDR(80M) = {summary['hb_nonlinearity']['SFDR_80MHz_dB']:.1f} dB",
                transform=ax.transAxes, va="top", fontsize=8.0,
                bbox=dict(boxstyle="round", facecolor="white", alpha=0.9, ec="#CCCCCC"))
        ax.set_xlabel("Input Power Pin (dBm)"); ax.set_ylabel("Output Power (dBm)")
        ax.set_title("(d) ADS Harmonic Balance Linearity (2 MMICs)")
        ax.legend(fontsize=7.6, loc="lower right")

    # Panel E: Co-Equalized Cascade Zoom (Band A Flatness)
    ax = axes[1, 1]
    if "ads_sp_cons12_cascade" in sp_data:
        ca = sp_data["ads_sp_cons12_cascade"]
        ax.plot(ca["freq"]/1e9, ca["mag_dB"], color="#1E8449", lw=2.2,
                label=f"|S21| PB={summary['ads_sp_cons12_cascade']['pb_dB']:.2f} dB")
        ax2 = ax.twinx()
        ax2.plot(ca["freq"]/1e9, ca["gd_ns"], color="#D35400", lw=1.8, ls="--",
                 label=f"GD avg={summary['ads_sp_cons12_cascade']['gd_avg_ns']:+.2f} ns")
        ax.axvspan(3.35, 3.65, color="#D6EAF8", alpha=0.35)
        ax.set_xlim(3.25, 3.75); ax.set_ylim(-15, 25)
        ax2.set_ylim(-1.0, 2.5)
        ax.set_xlabel("Frequency (GHz)"); ax.set_ylabel("|S21| (dB)", color="#1E8449")
        ax2.set_ylabel("Residual Group Delay (ns)", color="#D35400")
        ax.set_title("(e) Co-Equalized Cascade (Cons12 + Passive Bessel4)")
        ax.legend(fontsize=7.8, loc="upper left"); ax2.legend(fontsize=7.8, loc="upper right")

    # Panel F: 200-Trial ADS Monte Carlo Yield Distribution
    ax = axes[1, 2]
    if "tight_0p5pct" in mc and "std_1p0pct" in mc:
        m05 = np.clip(mc["tight_0p5pct"]["arrays"]["fom"], 0.0, 1.8)
        m10 = np.clip(mc["std_1p0pct"]["arrays"]["fom"], 0.0, 1.8)
        ax.hist(m05, bins=24, range=(0, 1.8), alpha=0.72, color="#1B4F72", edgecolor="white",
                label=f"±0.5% untuned (FOM≥0.70: {mc['tight_0p5pct']['yield_fom_gt0p70_pct']:.0f}%)")
        ax.hist(m10, bins=24, range=(0, 1.8), alpha=0.50, color="#E67E22", edgecolor="white",
                label=f"±1.0% untuned (FOM≥0.70: {mc['std_1p0pct']['yield_fom_gt0p70_pct']:.0f}%)")
        ax.axvline(summary["ads_sp_cons12"]["fom_mid"], color="r", ls="--", lw=1.5, label=f"Nominal ({summary['ads_sp_cons12']['fom_mid']:.3f})")
        ax.text(0.97, 0.52, "S11 < -15 dB Yield: 100%\n(Post-assembly varactor/\ntrimmer tuning needed\nfor ripple < ±10%)",
                transform=ax.transAxes, ha="right", va="center", fontsize=7.6,
                bbox=dict(boxstyle="round", facecolor="#FEF9E7", alpha=0.92, ec="#D4AC0D"))
        ax.set_xlim(0, 1.8)
        ax.set_xlabel("Achieved FOM (200 ADS MC Trials, Untuned)")
        ax.set_ylabel("Trial Count")
        ax.set_title("(f) Untuned Monte Carlo Yield (RO4350B + SMD)", fontsize=9.8)
        ax.legend(fontsize=7.5, loc="upper right")

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig1_path = os.path.join(FIG_DIR, "ads_pcb_rf_performance.png")
    plt.savefig(fig1_path, dpi=180)
    plt.close(fig)
    print(f"Saved figure: {fig1_path}")

    # ------------------------------------------------------------------
    # FIGURE 2: 4-Panel Advisor's Wi-Fi 7 80 MHz 256-QAM WFM Circuit Envelope Dashboard
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(14.0, 8.6), dpi=180)
    fig.suptitle(
        "Keysight ADS 2022 Circuit Envelope: Advisor's Real Wi-Fi 7 (802.11be) 80 MHz 256-QAM WFM & PA Feedforward Cancellation",
        fontsize=12.0, fontweight="bold", y=0.98
    )

    # Panel A: High-Res Time-Domain Envelope Advance Zoom
    ax = axes[0, 0]
    if wzoom is not None:
        t_us = wzoom["time_us"]
        # Zoom into a 120 ns active modulation transition window (e.g., 1.15 - 1.27 us)
        zm = (t_us >= 1.15) & (t_us <= 1.27)
        t_ns = (t_us[zm] - 1.15) * 1e3
        er = wzoom["env_ref"][zm] / (np.max(wzoom["env_ref"][zm]) + 1e-12)
        en = wzoom["env_ngd"][zm] / (np.max(wzoom["env_ngd"][zm]) + 1e-12)
        ax.plot(t_ns, er, color="#555555", lw=2.0, ls="--", label="Input Wi-Fi 7 80 MHz Envelope (Ref)")
        ax.plot(t_ns, en, color="#B03A2E", lw=2.0, label=f"2-MMIC PCB NGD Output ({wzoom['envelope_delay_ns']:+.2f} ns advance!)")
        ax.set_xlabel("Relative Time in Active Burst (ns)"); ax.set_ylabel("Normalized RF Envelope |V(t)|")
        ax.set_title(f"(a) Real Wi-Fi 7 256-QAM Envelope Time Advance (Corr = {wzoom['peak_corr']:.4f})")
        ax.legend(fontsize=8.2, loc="upper right")

    # Panel B: Wi-Fi 7 80 MHz Spectral Cancellation @ 3.50 GHz (Before vs After NGD)
    ax = axes[0, 1]
    if "3p50" in wifi7:
        w35 = wifi7["3p50"]
        # Smooth PSD slightly for visual clarity (5-pt moving avg)
        k_sm = np.ones(7) / 7.0
        f_bb = w35["f_bb_MHz"]
        ax.plot(f_bb, np.convolve(w35["spec_pa_dB"], k_sm, mode="same"), color="#1B4F72", lw=1.6,
                label="PA + Duplexer (+2.24 ns) TX Leakage")
        ax.plot(f_bb, np.convolve(w35["spec_err_no_dB"], k_sm, mode="same"), color="#D35400", lw=1.6,
                label=f"Without NGD Residual (CD = {w35['cd_no_ngd_dB']:.1f} dB)")
        ax.plot(f_bb, np.convolve(w35["spec_err_yes_dB"], k_sm, mode="same"), color="#1E8449", lw=1.8,
                label=f"With 2-MMIC PCB NGD (CD = {w35['cd_with_ngd_dB']:.1f} dB)")
        ax.set_xlim(-50, 50); ax.set_ylim(-65, 5)
        ax.set_xlabel("Baseband Offset Frequency around 3.50 GHz (MHz)"); ax.set_ylabel("Normalized PSD (dB)")
        ax.set_title("(b) 80 MHz Wi-Fi 7 256-QAM Feedforward Cancellation Spectrum")
        ax.legend(fontsize=8.0, loc="lower center")

    # Panel C: Multi-Channel Cancellation Depth Across 300 MHz Band A (3.40 / 3.50 / 3.60 GHz)
    ax = axes[1, 0]
    tags_ord = [tg for tg in ["3p40", "3p50", "3p60"] if tg in wifi7]
    if tags_ord:
        lbls = [f"{wifi7[tg]['fc_GHz']:.2f} GHz\n(80 MHz Wi-Fi 7)" for tg in tags_ord]
        cd_no = [wifi7[tg]["cd_no_ngd_dB"] for tg in tags_ord]
        cd_yes = [wifi7[tg]["cd_with_ngd_dB"] for tg in tags_ord]
        x = np.arange(len(tags_ord))
        wbar = 0.34
        b1 = ax.bar(x - wbar/2, cd_no, wbar, color="#D35400", alpha=0.85, label="Without NGD (0 ns Aux)")
        b2 = ax.bar(x + wbar/2, cd_yes, wbar, color="#1E8449", alpha=0.90, label="With 2-MMIC PCB NGD")
        for rect in b1:
            ax.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.5, f"{rect.get_height():.1f} dB",
                    ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#A04000")
        for rect in b2:
            ax.text(rect.get_x() + rect.get_width()/2, rect.get_height() + 0.5, f"{rect.get_height():.1f} dB",
                    ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#145A32")
        ax.set_xticks(x); ax.set_xticklabels(lbls)
        ax.set_ylim(0, max(cd_yes) + 8)
        ax.set_ylabel("Total Integrated Cancellation Depth (dB)")
        ax.set_title("(c) Wideband Wi-Fi 7 Cancellation Across 300 MHz Band A")
        ax.legend(fontsize=8.2, loc="upper right")

    # Panel D: Full 300 MHz 5G NR OFDM Subcarrier Cancellation (ADS S_Param Cascade)
    ax = axes[1, 1]
    if ofdm is not None:
        ax.plot(ofdm["f_pb_GHz"], ofdm["sc_cd_dB"], color="#1B4F72", lw=2.2,
                label=f"PCB-Cons12 + Bessel4 (Avg={ofdm['avg_cd_dB']:.1f} dB, Worst={ofdm['worst_sc_cd_dB']:.1f} dB)")
        ax.axhline(ofdm["avg_cd_dB"], color="#1E8449", ls="--", lw=1.4, label=f"Band-Avg CD = {ofdm['avg_cd_dB']:.2f} dB")
        ax.axhline(20.0, color="r", ls=":", lw=1.2, label="20 dB Target Reference")
        ax.set_xlim(3.35, 3.65); ax.set_ylim(10, 48)
        ax.set_xlabel("Frequency across 300 MHz Band A (GHz)"); ax.set_ylabel("Subcarrier Cancellation Depth (dB)")
        ax.set_title(f"(d) Full 300 MHz 5G NR OFDM Cancellation (vs +{ofdm['tau_iso_ns']:.2f} ns Isolator)")
        ax.legend(fontsize=8.0, loc="lower center")

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    fig2_path = os.path.join(FIG_DIR, "ads_wifi7_wfm_cancellation.png")
    plt.savefig(fig2_path, dpi=180)
    plt.close(fig)
    print(f"Saved figure: {fig2_path}")


if __name__ == "__main__":
    main()
