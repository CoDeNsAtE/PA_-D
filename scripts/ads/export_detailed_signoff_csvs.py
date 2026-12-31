"""
export_detailed_signoff_csvs.py
===============================
Extracts lightweight, GitHub-safe, human-readable CSV tables from the verified
Keysight ADS 2022 simulation results (`ads/signoff-data/`):

  1. `ads/signoff-data/csv/summary_metrics.csv`
     Master comparison table across all 4 SP configurations, HB nonlinearity,
     Wi-Fi 7 Circuit Envelope (3.40/3.50/3.60 GHz + Zoom), and 200-trial MC.
  2. `ads/signoff-data/csv/sp_inband_curves.csv`
     Clean 3.20-3.80 GHz (step 5 MHz) table of |S21|, |S11|, Group Delay (ns),
     and IEEE 290 K NF (dB) for PCB-Cons12, PCB-Cons12-3dB, PCB-Ultra16, and
     PCB-Cons12+Bessel4 Cascade.
  3. `ads/signoff-data/csv/hb_power_sweep.csv`
     ADS Harmonic Balance 1-tone P1dB & 2-tone IIP3 sweep table.
  4. `ads/signoff-data/csv/bom_component_values.csv`
     Exact PCB BOM table for all 3 2-MMIC NGD designs, Passive Bessel4 BPF,
     and the 4-layer Rogers RO4350B broadside-coupled stripline 90-deg hybrid.
  5. `ads/signoff-data/csv/mc_percentiles.csv`
     200-trial Monte Carlo distribution percentiles (P10/P25/P50/P75/P90) for
     ±0.5% and ±1.0% SMD tolerances (no raw waveform/trial bloat).
"""
import cmath
import csv
import json
import math
import os

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SIGNOFF_DIR = os.path.join(REPO_ROOT, "ads", "signoff-data")
PARSED_DIR = os.path.join(SIGNOFF_DIR, "parsed")
CSV_DIR = os.path.join(SIGNOFF_DIR, "csv")


def to_c(arr):
    return [complex(float(p[0]), float(p[1])) for p in arr]


def v_to_dbm(v_pair, r_load=50.0):
    v = complex(v_pair[0], v_pair[1])
    p_w = (abs(v) ** 2) / (2.0 * r_load)
    return 10.0 * math.log10(max(p_w, 1e-30) / 1e-3)


def unwrap_phase(angles):
    if not angles:
        return []
    out = [angles[0]]
    offset = 0.0
    for i in range(1, len(angles)):
        diff = angles[i] - angles[i - 1]
        if diff > math.pi:
            offset -= 2.0 * math.pi
        elif diff < -math.pi:
            offset += 2.0 * math.pi
        out.append(angles[i] + offset)
    return out


def calc_gd_ns(freq_hz, s21_c):
    n = len(freq_hz)
    ph = unwrap_phase([cmath.phase(z) for z in s21_c])
    gd = []
    for i in range(n):
        if i == 0:
            dw = 2.0 * math.pi * (freq_hz[1] - freq_hz[0])
            dp = ph[1] - ph[0]
        elif i == n - 1:
            dw = 2.0 * math.pi * (freq_hz[n - 1] - freq_hz[n - 2])
            dp = ph[n - 1] - ph[n - 2]
        else:
            dw = 2.0 * math.pi * (freq_hz[i + 1] - freq_hz[i - 1])
            dp = ph[i + 1] - ph[i - 1]
        gd.append(-(dp / dw) * 1e9)
    return gd


def percentile(vals, pct):
    s = sorted(vals)
    if not s:
        return 0.0
    k = (len(s) - 1) * (pct / 100.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return s[int(k)]
    return s[f] + (k - f) * (s[c] - s[f])


def export_summary_metrics(summary):
    rows = []
    for section, kv in summary.items():
        for k, v in kv.items():
            rows.append({"test_suite": section, "metric": k, "value": f"{v:.6g}" if isinstance(v, float) else str(v)})
    out = os.path.join(CSV_DIR, "summary_metrics.csv")
    with open(out, "w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=["test_suite", "metric", "value"])
        w.writeheader()
        w.writerows(rows)
    return out, len(rows)


def export_sp_inband():
    models = {
        "cons12": "ads_sp_cons12.json",
        "cons12_3db": "ads_sp_cons12_3db.json",
        "ultra16": "ads_sp_ultra16.json",
        "cascade": "ads_sp_cons12_cascade.json",
    }
    loaded = {}
    freq_ref = None
    for tag, fn in models.items():
        d = json.load(open(os.path.join(PARSED_DIR, fn), "r", encoding="utf-8"))["dense"]
        f = [float(x) for x in d["freq"]]
        s21 = to_c(d["S21"])
        s11 = to_c(d["S11"])
        gd = calc_gd_ns(f, s21)
        nf = [float(x) for x in d["nf2"]] if d.get("nf2") else [float("nan")] * len(f)
        loaded[tag] = {
            "freq": f,
            "s21_dB": [20.0 * math.log10(max(abs(z), 1e-15)) for z in s21],
            "s11_dB": [20.0 * math.log10(max(abs(z), 1e-15)) for z in s11],
            "gd_ns": gd,
            "nf_dB": nf,
        }
        if freq_ref is None:
            freq_ref = f

    # Export 3.20 - 3.80 GHz at 5 MHz steps (every 2nd point of 2.5 MHz grid)
    idxs = [i for i, fv in enumerate(freq_ref) if 3.20e9 - 1.0 <= fv <= 3.80e9 + 1.0][::2]

    fields = ["freq_GHz"]
    for tag in models:
        fields += [f"{tag}_S21_dB", f"{tag}_S11_dB", f"{tag}_GD_ns", f"{tag}_NF_dB"]

    rows = []
    spot_freqs = [3.35, 3.40, 3.45, 3.50, 3.55, 3.60, 3.65]
    spot_rows = {}
    for idx in idxs:
        f_ghz = freq_ref[idx] / 1e9
        row = {"freq_GHz": f"{f_ghz:.4f}"}
        for tag in models:
            m = loaded[tag]
            row[f"{tag}_S21_dB"] = f"{m['s21_dB'][idx]:.3f}"
            row[f"{tag}_S11_dB"] = f"{m['s11_dB'][idx]:.3f}"
            row[f"{tag}_GD_ns"] = f"{m['gd_ns'][idx]:.4f}"
            row[f"{tag}_NF_dB"] = f"{m['nf_dB'][idx]:.3f}" if math.isfinite(m["nf_dB"][idx]) else ""
        rows.append(row)
        for sf in spot_freqs:
            if abs(f_ghz - sf) < 1e-4:
                spot_rows[sf] = row

    out = os.path.join(CSV_DIR, "sp_inband_curves.csv")
    with open(out, "w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return out, len(rows), spot_rows


def export_hb_sweep():
    p1 = json.load(open(os.path.join(PARSED_DIR, "ads_hb_p1db.json"), "r", encoding="utf-8"))
    i3 = json.load(open(os.path.join(PARSED_DIR, "ads_hb_iip3.json"), "r", encoding="utf-8"))
    i3_map = {}
    for idx, pin in enumerate(i3["Pin_dBm"]):
        pf1 = v_to_dbm(i3["v_f1"][idx])
        pf2 = v_to_dbm(i3["v_f2"][idx])
        pim_lo = v_to_dbm(i3["v_im3_lo"][idx])
        pim_hi = v_to_dbm(i3["v_im3_hi"][idx])
        i3_map[round(pin, 2)] = (pf1, pf2, max(pim_lo, pim_hi))

    rows = []
    for idx, pin in enumerate(p1["Pin_dBm"]):
        pout = v_to_dbm(p1["v_out_fund"][idx])
        gain = pout - pin
        t = i3_map.get(round(pin, 2))
        rows.append({
            "Pin_dBm": f"{pin:.1f}",
            "Pout_1tone_dBm": f"{pout:.3f}",
            "Gain_1tone_dB": f"{gain:.3f}",
            "Pout_2tone_f1_dBm": f"{t[0]:.3f}" if t else "",
            "Pout_2tone_f2_dBm": f"{t[1]:.3f}" if t else "",
            "IM3_worst_dBm": f"{t[2]:.3f}" if t else "",
        })
    out = os.path.join(CSV_DIR, "hb_power_sweep.csv")
    with open(out, "w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return out, len(rows)


def export_bom(designs_data):
    rows = []
    # Hybrid geometry
    hyb = designs_data["stripline_hybrid"]
    for k in ("B_mm", "W_mm", "S_mm", "L_mm", "Er", "TanD"):
        rows.append({"block": "RO4350B_SBCLIN_Hyb90", "section": "4-Layer Stripline", "refdes": k, "type": "Geometry", "nodes": "1-4", "value": hyb[k], "unit": "mm" if "_mm" in k else "-", "Q": "-"})

    for d_key, d_label in [
        ("pcb_cons12_qu250", "PCB_Cons12"),
        ("pcb_cons12_3db_qu250", "PCB_Cons12_3dB"),
        ("pcb_ultra16_qu350", "PCB_Ultra16"),
    ]:
        d = designs_data["designs"][d_key]
        rows.append({"block": d_label, "section": "MMIC", "refdes": "MMIC1", "type": "RF_MMIC", "nodes": "ISO1->IN2", "value": f"{d['mmic1_gain_dB']:.3f}", "unit": "dB", "Q": "NF=2.2dB"})
        rows.append({"block": d_label, "section": "MMIC", "refdes": "MMIC2", "type": "RF_MMIC", "nodes": "ISO2->OUT", "value": f"{d['mmic2_gain_dB']:.3f}", "unit": "dB", "Q": "NF=2.2dB"})
        for sec_name in ("sec1", "sec2"):
            s = d[sec_name]
            rows.append({"block": d_label, "section": sec_name, "refdes": "C01", "type": "C_in", "nodes": "in-n1", "value": f"{s['C01_pF']:.5f}", "unit": "pF", "Q": f"{s['Q_C']:.0f}"})
            for k in range(s["N"]):
                rows.append({"block": d_label, "section": sec_name, "refdes": f"L{k+1}", "type": "L_shunt", "nodes": f"n{k+1}-gnd", "value": f"{s['L0_nH']:.3f}", "unit": "nH", "Q": f"{s['Q_L']:.0f}"})
                rows.append({"block": d_label, "section": sec_name, "refdes": f"C{k+1}", "type": "C_shunt", "nodes": f"n{k+1}-gnd", "value": f"{s['C_sh_pF'][k]:.5f}", "unit": "pF", "Q": f"{s['Q_C']:.0f}"})
                rk = s["R_sh_Ohm"][k]
                if rk is not None and rk < 9.9e4:
                    rows.append({"block": d_label, "section": sec_name, "refdes": f"R{k+1}", "type": "R_damp", "nodes": f"n{k+1}-gnd", "value": f"{rk:.2f}", "unit": "Ohm", "Q": "-"})
            for cp in s["couplings"]:
                i, j = cp["nodes"]
                kind = "Adj" if j == i + 1 else "Cross"
                rows.append({"block": d_label, "section": sec_name, "refdes": f"{cp['type']}{'c' if kind=='Adj' else 'x'}_{i}_{j}", "type": f"{cp['type']}_{kind}", "nodes": f"n{i}-n{j}", "value": f"{cp['val']:.5f}", "unit": cp["unit"], "Q": f"{s['Q_C'] if cp['type']=='C' else min(s['Q_L'],150.0):.0f}"})

    b4 = designs_data["bessel4_bpf"]
    for nm, k in [("C01", "C01_pF"), ("C12", "C12_pF"), ("C23", "C23_pF"), ("C34", "C34_pF"), ("C45", "C45_pF")]:
        rows.append({"block": "Passive_Bessel4_BPF", "section": "BPF", "refdes": nm, "type": "C_coup", "nodes": nm, "value": f"{b4[k]:.5f}", "unit": "pF", "Q": f"{b4['Q_C']:.0f}"})
    for k in range(4):
        rows.append({"block": "Passive_Bessel4_BPF", "section": "BPF", "refdes": f"L{k+1}", "type": "L_shunt", "nodes": f"n{k+1}-gnd", "value": f"{b4['L0_nH']:.3f}", "unit": "nH", "Q": f"{b4['Q_L']:.0f}"})
        rows.append({"block": "Passive_Bessel4_BPF", "section": "BPF", "refdes": f"C{k+1}", "type": "C_shunt", "nodes": f"n{k+1}-gnd", "value": f"{b4['C_sh_pF'][k]:.5f}", "unit": "pF", "Q": f"{b4['Q_C']:.0f}"})

    out = os.path.join(CSV_DIR, "bom_component_values.csv")
    with open(out, "w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=["block", "section", "refdes", "type", "nodes", "value", "unit", "Q"])
        w.writeheader()
        w.writerows(rows)
    return out, len(rows)


def export_mc_percentiles():
    rows = []
    for label, fn in [("tight_0p5pct", "ads_mc_tight_0p5pct.json"), ("std_1p0pct", "ads_mc_std_1p0pct.json")]:
        mc = json.load(open(os.path.join(PARSED_DIR, fn), "r", encoding="utf-8"))
        ngds, max_s11s, pbs = [], [], []
        for tr in mc["trials"]:
            f = [float(x) for x in tr["freq"]]
            s21 = to_c(tr["S21"])
            s11 = to_c(tr["S11"])
            gd = calc_gd_ns(f, s21)
            inb_idx = [i for i, fv in enumerate(f) if 3.35e9 <= fv <= 3.65e9]
            s21_db = [20.0 * math.log10(max(abs(s21[i]), 1e-15)) for i in inb_idx]
            s11_db = [20.0 * math.log10(max(abs(s11[i]), 1e-15)) for i in inb_idx]
            gd_in = [gd[i] for i in inb_idx]
            ngds.append(-sum(gd_in) / len(gd_in))
            max_s11s.append(max(s11_db))
            pbs.append(max(s21_db) - min(s21_db))

        for metric_name, a in [("NGD_avg_ns", ngds), ("Max_S11_dB", max_s11s), ("Passband_PB_dB", pbs)]:
            mean_v = sum(a) / len(a)
            std_v = math.sqrt(sum((x - mean_v) ** 2 for x in a) / len(a))
            p10, p25, p50, p75, p90 = [percentile(a, p) for p in (10, 25, 50, 75, 90)]
            rows.append({
                "tolerance_case": label,
                "n_trials": len(a),
                "metric": metric_name,
                "mean": f"{mean_v:.3f}",
                "std": f"{std_v:.3f}",
                "P10": f"{p10:.3f}",
                "P25": f"{p25:.3f}",
                "P50_median": f"{p50:.3f}",
                "P75": f"{p75:.3f}",
                "P90": f"{p90:.3f}",
            })
    out = os.path.join(CSV_DIR, "mc_percentiles.csv")
    with open(out, "w", newline="", encoding="utf-8") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    return out, len(rows), rows


def main():
    os.makedirs(CSV_DIR, exist_ok=True)
    summary = json.load(open(os.path.join(SIGNOFF_DIR, "ads_verification_summary.json"), "r", encoding="utf-8"))
    designs = json.load(open(os.path.join(SIGNOFF_DIR, "pcb_folded_designs.json"), "r", encoding="utf-8"))

    f1, n1 = export_summary_metrics(summary)
    f2, n2, spots = export_sp_inband()
    f3, n3 = export_hb_sweep()
    f4, n4 = export_bom(designs)
    f5, n5, mc_rows = export_mc_percentiles()

    print(f"Exported 5 clean CSVs into {CSV_DIR}:")
    for f, n in [(f1, n1), (f2, n2), (f3, n3), (f4, n4), (f5, n5)]:
        print(f"  - {os.path.basename(f)}: {n} rows ({os.path.getsize(f)} bytes)")

    print("\n=== In-Band Spot Table (3.35 - 3.65 GHz) ===")
    for sf in sorted(spots):
        r = spots[sf]
        print(
            f"  {sf:.2f} GHz | Cons12: S21={r['cons12_S21_dB']}dB GD={r['cons12_GD_ns']}ns S11={r['cons12_S11_dB']}dB NF={r['cons12_NF_dB']}dB"
            f" | Ultra16: S21={r['ultra16_S21_dB']}dB GD={r['ultra16_GD_ns']}ns S11={r['ultra16_S11_dB']}dB"
            f" | Casc: S21={r['cascade_S21_dB']}dB GD={r['cascade_GD_ns']}ns"
        )

    print("\n=== MC Percentiles ===")
    for r in mc_rows:
        print(f"  {r['tolerance_case']} | {r['metric']}: mean={r['mean']} std={r['std']} P10={r['P10']} P50={r['P50_median']} P90={r['P90']}")


if __name__ == "__main__":
    main()
