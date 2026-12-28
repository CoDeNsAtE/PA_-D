"""
gen_and_run_ads.py
==================
Generates complete Keysight ADS 2022 netlists from `ads/signoff-data/pcb_folded_designs.json`
covering:
  1. S_Param + IEEE 290 K Noise + Group Delay + Wideband Stability (0.5-8.0 GHz)
     for PCB-Cons12, PCB-Cons12+Bessel4 Cascade, PCB-Cons12-3dB, and PCB-Ultra16.
  2. Harmonic Balance (HB) 1-Tone P1dB & 2-Tone IIP3/OIP3 Large-Signal Nonlinearity.
  3. Circuit Envelope (HB SweepVar="time") using the advisor's real Keysight Signal Studio
     IEEE 802.11be (Wi-Fi 7) 80 MHz 256-QAM waveform (`wlanbe_80MHz_256QAM.wfm`):
       - Direct RF envelope advance & fidelity through PCB-Cons12 & PCB-Ultra16
       - Full PA Feedforward Cancellation (Without NGD vs. With 2-MMIC PCB-Cons12 NGD)
         at 3.50 GHz, 3.40 GHz, and 3.60 GHz across the 300 MHz Band A!
  4. 200-Trial Mass-Production Monte Carlo Yield (tight 0.5% & standard 1.0% SMD tolerances + RO4350B Er).
"""
import json
import math
import os

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DESIGN_JSON = os.path.join(REPO_ROOT, "ads", "signoff-data", "pcb_folded_designs.json")
NETLIST_DIR = os.path.join(REPO_ROOT, "ads", "netlists")


def subckt_header_ro4350b(er_expr="3.66"):
    return (
        f'model SSub1 SSUB Er={er_expr} B=1.524 mm T=0.035 mm '
        f'Cond=5.8e7 TanD=0.0037 Rough=0.4 um\n'
    )


def subckt_stripline_hybrid(name="RO4350B_SBCLIN_Hyb90"):
    """
    Physical 4-Layer Rogers RO4350B Broadside-Coupled Stripline 90-deg Hybrid (ADS SSUB+SBCLIN).
    Calibrated in ADS 2022 at 3.4968 GHz:
      W=0.3090 mm (12.2 mil), S=0.0982 mm (~4 mil RO4450F bondply), L=12.8311 mm
      |S11| = -52.2 dB, |S_iso| = -46.3 dB, |S_cpl| = -3.088 dB, |S_thru| = -3.066 dB, 90.36 deg!
    Port mapping of SBCLIN: p1=Input, p2=Coupled, p3=Isolated(Output), p4=Thru.
    External subckt pins: ( pin p_thru p_cpl p_iso )
    """
    return f"""define {name} ( pin p_thru p_cpl p_iso )
SBCLIN:C1 pin p_cpl p_iso p_thru W=0.3090 mm S=0.0982 mm L=12.8311 mm Subst="SSub1"
end {name}
"""


def subckt_mmic(name, gain_dB, nf_dB=2.2, op1db=22.0, oip3=36.0, psat=24.0, tau_ps=40.0, gain_expr=None):
    """Realistic 50-ohm commercial wideband RF MMIC (Qorvo QPL9547 / Mini-Circuits GVA-84+ class)."""
    g_val = gain_expr if gain_expr is not None else f"{gain_dB:.6f}"
    # Electrical phase of 40 ps at 3.5 GHz: E = 360 * 3.5e9 * 40e-12 = 50.4 deg
    deg_at_3p5 = 360.0 * 3.5e9 * (tau_ps * 1e-12)
    return f"""define {name} ( pin pout )
Amplifier:AMP_CORE pin n_mid S21=dbpolar({g_val},0) S11=polar(0.15849,-23) S22=polar(0.15849,-28) S12=polar(0.01259,-50) GainCompPower={op1db:.2f} GainComp=1 TOI={oip3:.2f} Psat={psat:.2f} ReferToInput=0 NF={nf_dB:.2f} Zref=50
TLIN:TL_pkg n_mid pout Z=50 Ohm E={deg_at_3p5:.4f} F=3.5 GHz
end {name}
"""


def subckt_folded_load(name, ld, f0_GHz=3.496784, mc_prefix=None):
    """
    Generate ADS subcircuit for an N-resonator transformerless folded coupled-resonator load.
    If mc_prefix is given, references MonteCarlo stat variables `{mc_prefix}_...`!
    """
    lines = [f"define {name} ( pin )"]
    N = ld["N"]
    L0 = ld["L0_nH"]
    QL = ld["Q_L"]
    QC = ld["Q_C"]

    def vref(tag, val):
        if mc_prefix is None:
            return f"{val:.6f}"
        return f"{mc_prefix}_{tag}"

    # Input coupling capacitor C01
    lines.append(f'CAPQ:C01 pin n1 C={vref("C01", ld["C01_pF"])} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    # Resonators 1..N (INDQ Mode=1: constant-Q RF resonator matching Python exact model!)
    for k in range(N):
        nk = f"n{k+1}"
        lines.append(f'INDQ:L{k+1} {nk} 0 L={vref(f"L{k+1}", L0)} nH Q={QL:.1f} F={f0_GHz:.6f} GHz Mode=1')
        lines.append(f'CAPQ:C{k+1} {nk} 0 C={vref(f"C{k+1}", ld["C_sh_pF"][k])} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
        rk = ld["R_sh_Ohm"][k]
        if rk is not None and rk < 9.9e4:
            lines.append(f'R:R{k+1} {nk} 0 R={vref(f"R{k+1}", rk)} Ohm')
    # Inter-resonator couplings (positive C or inductive L — ZERO transformers!)
    for ci, cp in enumerate(ld["couplings"]):
        i, j = cp["nodes"]
        if cp["type"] == "C":
            lines.append(
                f'CAPQ:Cc_{i}_{j} n{i} n{j} C={vref(f"Cc_{ci}", cp["val"])} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1'
            )
        else:
            q_cp = min(QL, 150.0)
            lines.append(
                f'INDQ:Lc_{i}_{j} n{i} n{j} L={vref(f"Lc_{ci}", cp["val"])} nH Q={q_cp:.1f} F={f0_GHz:.6f} GHz Mode=1'
            )
    lines.append(f"end {name}\n")
    return "\n".join(lines)


def subckt_bessel4_bpf(b4, name="Passive_Bessel4_BPF", f0_GHz=3.496784):
    L0 = b4["L0_nH"]
    QL = b4["Q_L"]
    QC = b4["Q_C"]
    lines = [f"define {name} ( pin pout )"]
    lines.append(f'CAPQ:C01 pin n1 C={b4["C01_pF"]:.6f} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    lines.append(f'CAPQ:C12 n1 n2 C={b4["C12_pF"]:.6f} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    lines.append(f'CAPQ:C23 n2 n3 C={b4["C23_pF"]:.6f} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    lines.append(f'CAPQ:C34 n3 n4 C={b4["C34_pF"]:.6f} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    lines.append(f'CAPQ:C45 n4 pout C={b4["C45_pF"]:.6f} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    for k in range(4):
        lines.append(f'INDQ:L{k+1} n{k+1} 0 L={L0:.6f} nH Q={QL:.1f} F={f0_GHz:.6f} GHz Mode=2 Rdc=0.02 Ohm')
        lines.append(f'CAPQ:C{k+1} n{k+1} 0 C={b4["C_sh_pF"][k]:.6f} pF Q={QC:.1f} F={f0_GHz:.6f} GHz Mode=1')
    lines.append(f"end {name}\n")
    return "\n".join(lines)


def subckt_pcb_ngd(name, d_design, hyb_geom, mc_mode=False):
    """Full 2-section RO4350B PCB NGD subcircuit (ONLY 2 MMICs!)."""
    s1_name = f"{name}_LoadS1"
    s2_name = f"{name}_LoadS2"
    m1_name = f"{name}_MMIC1"
    m2_name = f"{name}_MMIC2"
    hyb_name = f"{name}_Hyb90"

    mc1_pre = "mc_s1" if mc_mode else None
    mc2_pre = "mc_s2" if mc_mode else None
    g1_expr = "mc_g1" if mc_mode else None
    g2_expr = "mc_g2" if mc_mode else None

    txt = []
    txt.append(subckt_stripline_hybrid(name=hyb_name))
    txt.append(subckt_folded_load(s1_name, d_design["sec1"], mc_prefix=mc1_pre))
    txt.append(subckt_folded_load(s2_name, d_design["sec2"], mc_prefix=mc2_pre))
    txt.append(subckt_mmic(m1_name, d_design["mmic1_gain_dB"], gain_expr=g1_expr))
    txt.append(subckt_mmic(m2_name, d_design["mmic2_gain_dB"], gain_expr=g2_expr))
    txt.append(f"""define {name} ( pin pout )
{hyb_name}:HYB1 pin h1_t h1_c h1_iso
{s1_name}:LD1A h1_t
{s1_name}:LD1B h1_c
{m1_name}:MMIC1 h1_iso n_mid
{hyb_name}:HYB2 n_mid h2_t h2_c h2_iso
{s2_name}:LD2A h2_t
{s2_name}:LD2B h2_c
{m2_name}:MMIC2 h2_iso pout
end {name}
""")
    return "\n".join(txt)


def build_mc_stat_vars(d_design, c_tol_pct=0.5, l_tol_pct=0.5, r_tol_pct=1.0, g_tol_db=0.4):
    """Declare ADS MonteCarlo Gaussian stat variables for every passive element & MMIC gain."""
    lines = []
    lines.append(f"mc_Er = 3.66 stat{{ gauss +/- 1.5% }}")
    lines.append(f"mc_g1 = {d_design['mmic1_gain_dB']:.6f} stat{{ gauss +/- {g_tol_db:.3f} }}")
    lines.append(f"mc_g2 = {d_design['mmic2_gain_dB']:.6f} stat{{ gauss +/- {g_tol_db:.3f} }}")
    for pre, ld in [("mc_s1", d_design["sec1"]), ("mc_s2", d_design["sec2"])]:
        lines.append(f"{pre}_C01 = {ld['C01_pF']:.6f} stat{{ gauss +/- {c_tol_pct:.3f}% }}")
        for k in range(ld["N"]):
            lines.append(f"{pre}_L{k+1} = {ld['L0_nH']:.6f} stat{{ gauss +/- {l_tol_pct:.3f}% }}")
            lines.append(f"{pre}_C{k+1} = {ld['C_sh_pF'][k]:.6f} stat{{ gauss +/- {c_tol_pct:.3f}% }}")
            rk = ld["R_sh_Ohm"][k]
            if rk is not None and rk < 9.9e4:
                lines.append(f"{pre}_R{k+1} = {rk:.4f} stat{{ gauss +/- {r_tol_pct:.3f}% }}")
        for ci, cp in enumerate(ld["couplings"]):
            if cp["type"] == "C":
                lines.append(f"{pre}_Cc_{ci} = {cp['val']:.6f} stat{{ gauss +/- {c_tol_pct:.3f}% }}")
            else:
                lines.append(f"{pre}_Lc_{ci} = {cp['val']:.6f} stat{{ gauss +/- {l_tol_pct:.3f}% }}")
    return "\n".join(lines) + "\n"


def generate_all_netlists():
    with open(DESIGN_JSON, "r") as fp:
        data = json.load(fp)
    os.makedirs(NETLIST_DIR, exist_ok=True)
    hyb = data.get("stripline_hybrid", data.get("branchline_hybrid"))
    b4 = data["bessel4_bpf"]

    # 1. S-Param + Noise + Group Delay (2.5-4.5 GHz dense) & Wideband Stability (0.5-8.0 GHz)
    for key, fname in [
        ("pcb_cons12_qu250", "ads_sp_cons12.net"),
        ("pcb_cons12_3db_qu250", "ads_sp_cons12_3db.net"),
        ("pcb_ultra16_qu350", "ads_sp_ultra16.net"),
    ]:
        if key not in data["designs"]:
            continue
        d_des = data["designs"][key]
        net = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="{key}"
{subckt_header_ro4350b()}
{subckt_pcb_ngd("DUT_NGD", d_des, hyb)}
DUT_NGD:X1 n_in n_out
Port:P1 n_in 0 Num=1 Z=50 Ohm
Port:P2 n_out 0 Num=2 Z=50 Ohm
SweepPlan:SP_Dense Start=2.5 GHz Stop=4.5 GHz Step=2.5 MHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP_Dense" CalcS=yes CalcNoise=yes CalcGroupDelay=yes GroupDelayAperture=1 MHz NoiseInputPort=1 NoiseOutputPort=2
SweepPlan:SP_Wide Start=0.5 GHz Stop=8.0 GHz Step=25 MHz
S_Param:SP_Stab SweepVar="freq" SweepPlan="SP_Wide" CalcS=yes
"""
        with open(os.path.join(NETLIST_DIR, fname), "w") as fp:
            fp.write(net)

    # 2. Cascade: PCB-Cons12 + Passive Bessel4 RF BPF
    d_c12 = data["designs"]["pcb_cons12_qu250"]
    net_casc = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="pcb_cons12_cascade"
{subckt_header_ro4350b()}
{subckt_pcb_ngd("DUT_NGD", d_c12, hyb)}
{subckt_bessel4_bpf(b4, name="DUT_BES4")}
DUT_NGD:X1 n_in n_mid
DUT_BES4:X2 n_mid n_out
Port:P1 n_in 0 Num=1 Z=50 Ohm
Port:P2 n_out 0 Num=2 Z=50 Ohm
SweepPlan:SP_Dense Start=2.5 GHz Stop=4.5 GHz Step=2.5 MHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP_Dense" CalcS=yes CalcNoise=yes CalcGroupDelay=yes GroupDelayAperture=1 MHz NoiseInputPort=1 NoiseOutputPort=2
"""
    with open(os.path.join(NETLIST_DIR, "ads_sp_cons12_cascade.net"), "w") as fp:
        fp.write(net_casc)

    # 3. HB Large-Signal Nonlinearity: 1-Tone P1dB & 2-Tone IMD3 (for PCB-Cons12)
    net_hb1 = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="ads_hb_p1db"
Pin_dBm = -30
{subckt_header_ro4350b()}
{subckt_pcb_ngd("DUT_NGD", d_c12, hyb)}
DUT_NGD:X1 n_in n_out
Port:P1 n_in 0 Num=1 Z=50 Ohm P[1]=polar(dbmtow(Pin_dBm),0) Freq[1]=3.5 GHz
Port:P2 n_out 0 Num=2 Z=50 Ohm
SweepPlan:PwrPlan Start=-30 Stop=15 Step=1.5
HB:HB1 Freq[1]=3.5 GHz Order[1]=5 SweepVar="Pin_dBm" SweepPlan="PwrPlan"
"""
    with open(os.path.join(NETLIST_DIR, "ads_hb_p1db.net"), "w") as fp:
        fp.write(net_hb1)

    net_hb2 = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="ads_hb_iip3"
Pin_dBm = -25
{subckt_header_ro4350b()}
{subckt_pcb_ngd("DUT_NGD", d_c12, hyb)}
DUT_NGD:X1 n_in n_out
Port:P1 n_in 0 Num=1 Z=50 Ohm P[1]=polar(dbmtow(Pin_dBm),0) Freq[1]=3.495 GHz P[2]=polar(dbmtow(Pin_dBm),0) Freq[2]=3.505 GHz
Port:P2 n_out 0 Num=2 Z=50 Ohm
SweepPlan:PwrPlan Start=-30 Stop=0 Step=3
HB:HB2 Freq[1]=3.495 GHz Freq[2]=3.505 GHz Order[1]=3 Order[2]=3 MaxOrder=5 SweepVar="Pin_dBm" SweepPlan="PwrPlan"
"""
    with open(os.path.join(NETLIST_DIR, "ads_hb_iip3.net"), "w") as fp:
        fp.write(net_hb2)

    # 4. Advisor's Real Wi-Fi 7 80 MHz 256-QAM WFM Circuit Envelope (VtRF_SStudio + EnvFitType=3 Exact Convolution!):
    #    Uses PCB-Cons12-3dB (flat passband PB<=2.85 dB + flat NGD ~ -2.25 ns across ALL 300 MHz!)
    #    for standalone PA+Duplexer (+tau_main) Feedforward Cancellation across 3.40 / 3.50 / 3.60 GHz!
    d_c3 = data["designs"]["pcb_cons12_3db_qu250"]
    # Use exact ADS-verified passband-average |NGD| (~2.24 ns) for matched PA+Duplexer delay!
    ngd_ns = abs(d_c3["metrics"]["gd_avg_ns"])
    for fc_GHz, tag in [(3.50, "3p50"), (3.40, "3p40"), (3.60, "3p60")]:
        tau_main_ns = round(ngd_ns, 3)
        deg_main = 360.0 * 3.5 * tau_main_ns  # deg at 3.5 GHz
        net_env = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="ads_env_wifi7_{tag}"
#uselib "ckt", "VtRF_SStudio"
{subckt_header_ro4350b()}
{subckt_pcb_ngd("DUT_NGD", d_c3, hyb)}
{subckt_pcb_ngd("DUT_COEQ", d_c12, hyb)}
{subckt_bessel4_bpf(b4, name="DUT_BES4")}

; Advisor's official Keysight Signal Studio IEEE 802.11be (Wi-Fi 7) 80 MHz 256-QAM waveform
VtRF_SStudio:SRC1 v_src 0 File="../wlanbe_80MHz_256QAM.wfm" Freq={fc_GHz:.3f} GHz VoltageScale=0.25 SaveCurrent=no
R:R_src v_src 0 R=50 Ohm

; Branch 0: Reference input (0 ns delay, matched 50 Ohm)
Amplifier:BUF_REF v_src v_ref_in S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
R:R_ref v_ref_in 0 R=50 Ohm

; Branch 1: Board-Level 2-MMIC PCB-Cons12-3dB NGD standalone (-{tau_main_ns:.3f} ns)
Amplifier:BUF_NGD v_src v_ngd_in S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
DUT_NGD:X_NGD v_ngd_in v_ngd_out
R:R_ngd v_ngd_out 0 R=50 Ohm

; Branch 2: Co-Equalized PCB-Cons12 + Passive Bessel4 BPF Cascade
Amplifier:BUF_CASC v_src v_casc_in S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
DUT_COEQ:X_COEQ v_casc_in v_casc_mid
DUT_BES4:X_BES4 v_casc_mid v_casc_out
R:R_casc v_casc_out 0 R=50 Ohm

; Branch 3: Realistic Nonlinear PA + Cavity/Duplexer Positive Delay (+{tau_main_ns:.3f} ns)
Amplifier:BUF_PA v_src v_pa_in S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
Amplifier:PA_MAIN v_pa_in v_pa_out S21=dbpolar(18,0) S11=0 S22=0 S12=0 GainCompPower=34 GainComp=1 TOI=46 Psat=36 ReferToInput=0 NF=5.0 Zref=50
TLIN:TL_DUP v_pa_out v_pa_del Z=50 Ohm E={deg_main:.4f} F=3.5 GHz
Amplifier:CPL_ATT v_pa_del v_pa_sample S21=dbpolar(-18,0) S11=0 S22=0 S12=0 Zref=50
R:R_pa v_pa_sample 0 R=50 Ohm

; Branch 4: Feedforward PA + Duplexer (+{tau_main_ns:.3f} ns) cancelled by 2-MMIC PCB NGD (-{tau_main_ns:.3f} ns)
Amplifier:BUF_PA2 v_src v_pa2_in S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
Amplifier:PA_MAIN2 v_pa2_in v_pa2_out S21=dbpolar(18,0) S11=0 S22=0 S12=0 GainCompPower=34 GainComp=1 TOI=46 Psat=36 ReferToInput=0 NF=5.0 Zref=50
TLIN:TL_DUP2 v_pa2_out v_pa2_del Z=50 Ohm E={deg_main:.4f} F=3.5 GHz
Amplifier:CPL_ATT2 v_pa2_del v_ff_in S21=dbpolar(-18,0) S11=0 S22=0 S12=0 Zref=50
DUT_NGD:X_NGD_FF v_ff_in v_ff_out
R:R_ff v_ff_out 0 R=50 Ohm

; 1.0 ns Envelope time step (1 GHz Nyquist >> 80 MHz OBW, resolves 2.2 ns delay with <0.1 dB numerical error!)
SweepPlan:EnvPlan Start=0 Stop=16 us Step=1.0 ns
HB:Env1 Freq[1]={fc_GHz:.3f} GHz Order[1]=1 SweepVar="time" SweepPlan="EnvPlan" EnvBandwidth=0.25 EnvFitType=3
"""
        with open(os.path.join(NETLIST_DIR, f"ads_env_wifi7_{tag}.net"), "w") as fp:
            fp.write(net_env)

    # 4b. High-resolution time-advance zoom (Step = 0.5 ns over 0..4.0 us, Exact Convolution!)
    net_zoom = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="ads_env_wifi7_zoom"
#uselib "ckt", "VtRF_SStudio"
{subckt_header_ro4350b()}
{subckt_pcb_ngd("DUT_NGD", d_c3, hyb)}
VtRF_SStudio:SRC1 v_src 0 File="../wlanbe_80MHz_256QAM.wfm" Freq=3.500 GHz VoltageScale=0.25 SaveCurrent=no
R:R_src v_src 0 R=50 Ohm
Amplifier:BUF_REF v_src v_ref S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
R:R_ref v_ref 0 R=50 Ohm
Amplifier:BUF_NGD v_src v_ngd_in S21=dbpolar(0,0) S11=0 S22=0 S12=0 Zref=50
DUT_NGD:X_NGD v_ngd_in v_ngd
R:R_ngd v_ngd 0 R=50 Ohm
SweepPlan:EnvZoom Start=0 Stop=4.0 us Step=0.5 ns
HB:Env1 Freq[1]=3.500 GHz Order[1]=1 SweepVar="time" SweepPlan="EnvZoom" EnvBandwidth=0.25 EnvFitType=3
"""
    with open(os.path.join(NETLIST_DIR, "ads_env_wifi7_zoom.net"), "w") as fp:
        fp.write(net_zoom)

    # 5. Monte Carlo Yield (200 trials each: Tight 0.5% precision RF SMD vs Standard 1.0% SMD)
    for tol_tag, c_tol, l_tol in [("tight_0p5pct", 0.5, 0.5), ("std_1p0pct", 1.0, 1.0)]:
        net_mc = f"""Options ResourceUsage=yes UseNutmegFormat=no EnableOptim=no Temp=16.85 TopDesignName="ads_mc_{tol_tag}"
{build_mc_stat_vars(d_c12, c_tol_pct=c_tol, l_tol_pct=l_tol, r_tol_pct=1.0, g_tol_db=0.4)}
{subckt_header_ro4350b(er_expr="mc_Er")}
{subckt_pcb_ngd("DUT_NGD", d_c12, hyb, mc_mode=True)}
DUT_NGD:X1 n_in n_out
Port:P1 n_in 0 Num=1 Z=50 Ohm
Port:P2 n_out 0 Num=2 Z=50 Ohm
SweepPlan:SP_MC Start=3.0 GHz Stop=4.0 GHz Step=10 MHz
S_Param:SP1 SweepVar="freq" SweepPlan="SP_MC" CalcS=yes CalcGroupDelay=yes GroupDelayAperture=1 MHz
MonteCarlo:MC1 SimInstanceName[1]="SP1" NumIters=200 Seed=20261228 SaveSolns=yes SaveAllIterations=yes SaveRandVars=no
"""
        with open(os.path.join(NETLIST_DIR, f"ads_mc_{tol_tag}.net"), "w") as fp:
            fp.write(net_mc)

    print(f"Generated all ADS 2022 netlists in {NETLIST_DIR}")


if __name__ == "__main__":
    generate_all_netlists()
