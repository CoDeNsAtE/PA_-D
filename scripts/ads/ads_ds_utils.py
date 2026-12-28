"""
ads_ds_utils.py
===============
Fast, exact parsers for Keysight ADS 2022 `dsdump` ASCII output covering:
  1. S_Param (+ Noise + Group Delay): freq -> S11, S12, S21, S22, gd21, nf2
  2. HB 1-Tone / 2-Tone Sweeps: Pin_dBm -> harmonic complex voltages
  3. Circuit Envelope (HB SweepVar="time"): time -> carrier complex envelope voltages
  4. MonteCarlo S_Param: mcTrial -> per-trial S11, S21, gd21 arrays
"""
import math
import re
import numpy as np

_CPLX_RE = re.compile(r"^\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)$")


def _parse_val(tok):
    m = _CPLX_RE.match(tok)
    if m:
        return complex(float(m.group(1)), float(m.group(2)))
    return float(tok)


def parse_dsdump_vectorset(text, vectorset_substr=None):
    """
    Generic streaming parser for ADS `dsdump` output.
    Returns dict:
      {
        "name": str,
        "indep_names": [...],
        "dep_names": [...],
        "leaves": [
           {"ivalues": {name: val, ...}, "x": [float...], "deps": {dep_name: [val...]}}
        ]
      }
    """
    lines = text.splitlines()
    n = len(lines)
    i = 0
    chosen = None

    while i < n:
        line = lines[i].strip()
        if line.startswith('* Vectorset name:'):
            vs_name = line.split('"')[1]
            # Parse header
            indep_names = []
            dep_names = []
            i += 1
            mode = None
            while i < n and not lines[i].startswith('----------'):
                s = lines[i].strip()
                if s.startswith('* Independent number of variables:'):
                    mode = 'indep'
                elif s.startswith('* Dependent number of variables:'):
                    mode = 'dep'
                elif mode in ('indep', 'dep') and re.match(r'^\d+:\s*"', s):
                    vname = s.split('"')[1]
                    if mode == 'indep':
                        indep_names.append(vname)
                    else:
                        dep_names.append(vname)
                i += 1

            match = (vectorset_substr is None) or (vectorset_substr in vs_name)
            leaves = []
            # Read leaves until next Vectorset or EOF
            while i < n:
                s = lines[i].strip()
                if s.startswith('* Vectorset name:'):
                    break
                if s.startswith('* Leaf node name:'):
                    ivalues = {}
                    n_deps = len(dep_names)
                    n_pts = 0
                    i += 1
                    while i < n:
                        s2 = lines[i].strip()
                        if s2.startswith('Ivalue '):
                            m_iv = re.match(r'^Ivalue\s+\d+:\s*"([^"]+)"\s*=\s*(.+)$', s2)
                            if m_iv:
                                ivalues[m_iv.group(1)] = float(m_iv.group(2).strip())
                        elif s2.startswith('* Number of dependents:'):
                            n_deps = int(s2.split(':')[1].strip())
                        elif s2.startswith('* Number of points:'):
                            n_pts = int(s2.split(':')[1].strip())
                            i += 1
                            break
                        i += 1

                    if match:
                        x_vals = []
                        deps = {dn: [] for dn in dep_names}
                        for _ in range(n_pts):
                            if i >= n:
                                break
                            hdr = lines[i].strip()
                            # Format: "0: 3300000000"
                            x_vals.append(float(hdr.split(':')[1].strip()))
                            i += 1
                            for d_idx in range(n_deps):
                                if i >= n:
                                    break
                                deps[dep_names[d_idx]].append(_parse_val(lines[i].strip()))
                                i += 1
                        leaves.append({"ivalues": ivalues, "x": x_vals, "deps": deps})
                    else:
                        # Skip points fast
                        i += n_pts * (1 + n_deps)
                else:
                    i += 1

            if match:
                chosen = {
                    "name": vs_name,
                    "indep_names": indep_names,
                    "dep_names": dep_names,
                    "leaves": leaves,
                }
                break
        else:
            i += 1

    if chosen is None:
        raise ValueError(f"Vectorset matching {vectorset_substr!r} not found in dsdump output")
    return chosen


def parse_sp_dataset(text):
    """Parse single S_Param vectorset into numpy arrays."""
    vs = parse_dsdump_vectorset(text, ".SP")
    leaf = vs["leaves"][0]
    freq = np.array(leaf["x"], dtype=float)
    deps = leaf["deps"]
    out = {"freq": freq}
    for key in ["S[1,1]", "S[1,2]", "S[2,1]", "S[2,2]"]:
        if key in deps:
            out[key] = np.array(deps[key], dtype=complex)
    for key in ["S.delay[2,1]", "nf[2]", "NFmin", "nf[1]"]:
        if key in deps:
            out[key] = np.array(deps[key], dtype=float)
    return out


def parse_mc_sp_dataset(text):
    """Parse MonteCarlo S_Param vectorset into list of per-trial dicts."""
    vs = parse_dsdump_vectorset(text, ".SP")
    trials = []
    for leaf in vs["leaves"]:
        tr_id = int(round(leaf["ivalues"].get("mcTrial", len(trials))))
        freq = np.array(leaf["x"], dtype=float)
        deps = leaf["deps"]
        trials.append({
            "trial": tr_id,
            "freq": freq,
            "S11": np.array(deps["S[1,1]"], dtype=complex),
            "S21": np.array(deps["S[2,1]"], dtype=complex),
            "gd21": np.array(deps["S.delay[2,1]"], dtype=float) if "S.delay[2,1]" in deps else None,
        })
    return trials


def parse_envelope_dataset(text, node_names, carrier_freq_Hz=None):
    """Parse ADS Circuit Envelope (HB SweepVar='time') fundamental complex envelope."""
    vs = parse_dsdump_vectorset(text, ".HB")
    times = []
    out = {nm: [] for nm in node_names}
    for leaf in vs["leaves"]:
        t = leaf["ivalues"].get("time")
        if t is None:
            continue
        freqs = leaf["x"]
        # Pick fundamental tone (index 1, or closest to carrier_freq_Hz)
        if carrier_freq_Hz is not None:
            f_idx = int(np.argmin([abs(fv - carrier_freq_Hz) for fv in freqs]))
        else:
            f_idx = 1 if len(freqs) > 1 else 0
        times.append(t)
        for nm in node_names:
            out[nm].append(leaf["deps"][nm][f_idx])
    res = {"time": np.array(times, dtype=float)}
    for nm in node_names:
        res[nm] = np.array(out[nm], dtype=complex)
    return res


def compute_rollett_k(S11, S12, S21, S22):
    """Compute exact Rollett stability factor K and Edwards-Sinsky mu."""
    delta = S11 * S22 - S12 * S21
    num = 1.0 - np.abs(S11) ** 2 - np.abs(S22) ** 2 + np.abs(delta) ** 2
    den = 2.0 * np.abs(S12 * S21) + 1e-30
    K = num / den
    mu_num = 1.0 - np.abs(S11) ** 2
    mu_den = np.abs(S22 - delta * np.conj(S11)) + np.abs(S12 * S21) + 1e-30
    mu = mu_num / mu_den
    return K, mu, np.abs(delta)


def compute_ngd_metrics(freq, S11, S21, nf2=None, fL=3.35e9, fH=3.65e9):
    """Compute standardized Band A NGD metrics from ADS S_Param output."""
    mag_dB = 20.0 * np.log10(np.maximum(np.abs(S21), 1e-15))
    s11_dB = 20.0 * np.log10(np.maximum(np.abs(S11), 1e-15))
    ph = np.unwrap(np.angle(S21))
    dw = 2.0 * math.pi * (freq[1] - freq[0])
    gd_s = -np.gradient(ph, dw)

    pb = (freq >= fL) & (freq <= fH)
    mag_pb = mag_dB[pb]
    gd_pb = gd_s[pb]
    s11_pb = s11_dB[pb]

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

    out = {
        "pb_dB": pb_dB,
        "A_dB": A_dB,
        "ngd_mid_ns": ngd_mid_ns,
        "ngd_0_ns": ngd_0_ns,
        "gd_avg_ns": float(np.mean(gd_pb) * 1e9),
        "ripple_pct": ripple_pct,
        "fom_mid": fom_mid,
        "fom_0": fom_0,
        "max_s11_dB": float(np.max(s11_pb)),
        "s21_f0_dB": float(mag_dB[idx0]),
    }
    if nf2 is not None:
        out["nf_avg_dB"] = float(np.mean(nf2[pb]))
        out["nf_f0_dB"] = float(nf2[idx0])
    return out
