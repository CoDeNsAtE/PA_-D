"""
remote_parse_ads.py
===================
Runs on mst002 right after `hpeesofsim` finishes.
Parses all ADS 2022 `.ds` files via `dsdump` and writes compact JSON signoff files
into `~/workspace/ads_PA_NGD/parsed/` for fast download and plotting.
"""
import json
import math
import os
import re
import subprocess
import sys

CPLX_RE = re.compile(r"^\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)$")


def pval(tok):
    m = CPLX_RE.match(tok)
    if m:
        return (float(m.group(1)), float(m.group(2)))
    return float(tok)


def run_dsdump(ds_path):
    cmd = (
        'export HPEESOF_DIR=/opt/ADS2022; export ADS_LICENSE_FILE=27009@mst002; '
        'export PATH=$HPEESOF_DIR/bin:$PATH; . sim-bootscript.sh >/dev/null 2>&1; '
        f'dsdump "{ds_path}"'
    )
    out = subprocess.check_output(["bash", "-c", cmd], text=True, stderr=subprocess.STDOUT)
    return out


def parse_vectorset(text, substr=None):
    lines = text.splitlines()
    n = len(lines)
    i = 0
    while i < n:
        line = lines[i].strip()
        if line.startswith("* Vectorset name:"):
            vs_name = line.split('"')[1]
            indep_names, dep_names = [], []
            i += 1
            mode = None
            while i < n and not lines[i].startswith("----------"):
                s = lines[i].strip()
                if s.startswith("* Independent number of variables:"):
                    mode = "indep"
                elif s.startswith("* Dependent number of variables:"):
                    mode = "dep"
                elif mode in ("indep", "dep") and re.match(r'^\d+:\s*"', s):
                    vname = s.split('"')[1]
                    (indep_names if mode == "indep" else dep_names).append(vname)
                i += 1

            match = (substr is None) or (substr in vs_name)
            leaves = []
            while i < n:
                s = lines[i].strip()
                if s.startswith("* Vectorset name:"):
                    break
                if s.startswith("* Leaf node name:"):
                    ivalues = {}
                    n_deps = len(dep_names)
                    n_pts = 0
                    i += 1
                    while i < n:
                        s2 = lines[i].strip()
                        if s2.startswith("Ivalue "):
                            m_iv = re.match(r'^Ivalue\s+\d+:\s*"([^"]+)"\s*=\s*(.+)$', s2)
                            if m_iv:
                                ivalues[m_iv.group(1)] = float(m_iv.group(2).strip())
                        elif s2.startswith("* Number of dependents:"):
                            n_deps = int(s2.split(":")[1].strip())
                        elif s2.startswith("* Number of points:"):
                            n_pts = int(s2.split(":")[1].strip())
                            i += 1
                            break
                        i += 1
                    if match:
                        xs = []
                        deps = {dn: [] for dn in dep_names}
                        for _ in range(n_pts):
                            if i >= n:
                                break
                            xs.append(float(lines[i].strip().split(":")[1].strip()))
                            i += 1
                            for d_idx in range(n_deps):
                                if i >= n:
                                    break
                                deps[dep_names[d_idx]].append(pval(lines[i].strip()))
                                i += 1
                        leaves.append({"ivalues": ivalues, "x": xs, "deps": deps})
                    else:
                        i += n_pts * (1 + n_deps)
                else:
                    i += 1
            if match:
                return {"name": vs_name, "indep_names": indep_names, "dep_names": dep_names, "leaves": leaves}
        else:
            i += 1
    return None


def parse_sp_file(ds_path, out_json):
    txt = run_dsdump(ds_path)
    vs1 = parse_vectorset(txt, "SP1.SP")
    res = {}
    if vs1:
        lf = vs1["leaves"][0]
        res["dense"] = {
            "freq": lf["x"],
            "S11": lf["deps"].get("S[1,1]"),
            "S12": lf["deps"].get("S[1,2]"),
            "S21": lf["deps"].get("S[2,1]"),
            "S22": lf["deps"].get("S[2,2]"),
            "gd21": lf["deps"].get("S.delay[2,1]"),
            "nf2": lf["deps"].get("nf[2]"),
        }
    vs_st = parse_vectorset(txt, "SP_Stab.SP")
    if vs_st:
        lf = vs_st["leaves"][0]
        res["wide"] = {
            "freq": lf["x"],
            "S11": lf["deps"].get("S[1,1]"),
            "S12": lf["deps"].get("S[1,2]"),
            "S21": lf["deps"].get("S[2,1]"),
            "S22": lf["deps"].get("S[2,2]"),
        }
    with open(out_json, "w") as fp:
        json.dump(res, fp)
    print(f"Parsed SP: {ds_path} -> {out_json} (dense={len(res.get('dense',{}).get('freq',[]))} pts)")


def parse_hb_p1db(ds_path, out_json):
    txt = run_dsdump(ds_path)
    vs = parse_vectorset(txt, ".HB")
    pins, vout1 = [], []
    for lf in vs["leaves"]:
        pins.append(lf["ivalues"]["Pin_dBm"])
        # Fund index 1 is 3.5 GHz
        vout1.append(lf["deps"]["n_out"][1])
    with open(out_json, "w") as fp:
        json.dump({"Pin_dBm": pins, "v_out_fund": vout1}, fp)
    print(f"Parsed HB P1dB: {len(pins)} power pts")


def parse_hb_iip3(ds_path, out_json):
    txt = run_dsdump(ds_path)
    vs = parse_vectorset(txt, ".HB")
    pins, f1_v, f2_v, im3_lo_v, im3_hi_v = [], [], [], [], []
    for lf in vs["leaves"]:
        pins.append(lf["ivalues"]["Pin_dBm"])
        freqs = lf["x"]
        vout = lf["deps"]["n_out"]
        def pick(ft):
            idx = min(range(len(freqs)), key=lambda k: abs(freqs[k] - ft))
            return vout[idx]
        f1_v.append(pick(3.495e9))
        f2_v.append(pick(3.505e9))
        im3_lo_v.append(pick(3.485e9))
        im3_hi_v.append(pick(3.515e9))
    with open(out_json, "w") as fp:
        json.dump({
            "Pin_dBm": pins, "v_f1": f1_v, "v_f2": f2_v,
            "v_im3_lo": im3_lo_v, "v_im3_hi": im3_hi_v
        }, fp)
    print(f"Parsed HB IIP3: {len(pins)} power pts")


def parse_env_file(ds_path, nodes, fc_Hz, out_json):
    txt = run_dsdump(ds_path)
    vs = parse_vectorset(txt, ".HB")
    times = []
    data = {nm: [] for nm in nodes}
    for lf in vs["leaves"]:
        t = lf["ivalues"].get("time")
        if t is None:
            continue
        freqs = lf["x"]
        f_idx = min(range(len(freqs)), key=lambda k: abs(freqs[k] - fc_Hz))
        times.append(t)
        for nm in nodes:
            if nm in lf["deps"]:
                data[nm].append(lf["deps"][nm][f_idx])
    with open(out_json, "w") as fp:
        json.dump({"time": times, "fc_Hz": fc_Hz, "nodes": data}, fp)
    print(f"Parsed Envelope: {ds_path} -> {len(times)} time pts")


def parse_mc_file(ds_path, out_json):
    txt = run_dsdump(ds_path)
    vs = parse_vectorset(txt, ".SP")
    trials = []
    for lf in vs["leaves"]:
        trials.append({
            "trial": int(round(lf["ivalues"].get("mcTrial", len(trials)))),
            "freq": lf["x"],
            "S11": lf["deps"]["S[1,1]"],
            "S21": lf["deps"]["S[2,1]"],
            "gd21": lf["deps"].get("S.delay[2,1]"),
        })
    with open(out_json, "w") as fp:
        json.dump({"n_trials": len(trials), "trials": trials}, fp)
    print(f"Parsed MC: {ds_path} -> {len(trials)} trials")


def main():
    base = os.path.expanduser("~/workspace/ads_PA_NGD/run")
    pdir = os.path.expanduser("~/workspace/ads_PA_NGD/parsed")
    os.makedirs(pdir, exist_ok=True)

    sp_map = [
        ("pcb_cons12_qu250.ds", "ads_sp_cons12.json"),
        ("pcb_cons12_3db_qu250.ds", "ads_sp_cons12_3db.json"),
        ("pcb_ultra16_qu350.ds", "ads_sp_ultra16.json"),
        ("pcb_cons12_cascade.ds", "ads_sp_cons12_cascade.json"),
    ]
    for dsf, outf in sp_map:
        dsp = os.path.join(base, dsf)
        if os.path.exists(dsp):
            parse_sp_file(dsp, os.path.join(pdir, outf))

    if os.path.exists(os.path.join(base, "ads_hb_p1db.ds")):
        parse_hb_p1db(os.path.join(base, "ads_hb_p1db.ds"), os.path.join(pdir, "ads_hb_p1db.json"))
    if os.path.exists(os.path.join(base, "ads_hb_iip3.ds")):
        parse_hb_iip3(os.path.join(base, "ads_hb_iip3.ds"), os.path.join(pdir, "ads_hb_iip3.json"))

    for tag, fc in [("3p50", 3.50e9), ("3p40", 3.40e9), ("3p60", 3.60e9)]:
        dsp = os.path.join(base, f"ads_env_wifi7_{tag}.ds")
        if os.path.exists(dsp):
            parse_env_file(
                dsp,
                ["v_ref_in", "v_ngd_out", "v_casc_out", "v_pa_sample", "v_ff_out"],
                fc,
                os.path.join(pdir, f"ads_env_wifi7_{tag}.json"),
            )

    dsp_z = os.path.join(base, "ads_env_wifi7_zoom.ds")
    if os.path.exists(dsp_z):
        parse_env_file(dsp_z, ["v_ref", "v_ngd"], 3.50e9, os.path.join(pdir, "ads_env_wifi7_zoom.json"))

    for tag in ["tight_0p5pct", "std_1p0pct"]:
        dsp_m = os.path.join(base, f"ads_mc_{tag}.ds")
        if os.path.exists(dsp_m):
            parse_mc_file(dsp_m, os.path.join(pdir, f"ads_mc_{tag}.json"))


if __name__ == "__main__":
    main()
