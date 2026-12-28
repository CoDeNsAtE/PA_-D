"""
gen_scheme1_skill.py
====================
Reads virtuoso/signoff-data/scheme1_rf_polished.json and generates the complete
Cadence Virtuoso SKILL script:
  virtuoso/scripts/08_build_pa_ngd_scheme1.il

Creates clean, modular, zero-error schematics & symbols in library PA_NGD:
  1. s1_hybrid_90_qwave        (4-pin exact lossless TEM lambda/4 3-dB coupled-line hybrid)
  2. s1_mmic_50ohm_ideal       (2-pin 50-ohm matched wideband RF MMIC, NF=2.50 dB)
  3. s1_brune_bp_stage         (2-pin RF Bandpass Brune section: 1 xfmr + 2 ind + 2 cap)
  4. s1_ext_bessel4_bandA      (2-pin 100% PASSIVE 4th-order Bessel RF extraction BPF, 3.5G/300M)
  5. s1_load_c12A_s1 / s2      (1-port passive Brune loads for Cons12 Band A)
  6. s1_load_a16A_s1 / s2      (1-port passive Brune loads for Aggr16 Band A)
  7. s1_load_c12B_s1 / s2      (1-port passive Brune loads for Cons12 Band B)
  8. s1_cons12_bandA           (Direct-RF 3.5 GHz / 300 MHz Cons12: 2 Hybrids + ONLY 2 MMICs!)
  9. s1_aggr16_bandA           (Direct-RF 3.5 GHz / 300 MHz Aggr16: 2 Hybrids + ONLY 2 MMICs!)
 10. s1_cons12_bandB           (Direct-RF 3.5 GHz / 1.3 GHz Cons12: 2 Hybrids + ONLY 2 MMICs!)
 11. Testbenches (50-ohm 2-port SP + Noise):
       tb_s1_cons12_bandA, tb_s1_cons12_cascade_bandA, tb_s1_aggr16_bandA, tb_s1_cons12_bandB
"""
import json
import math
import os

REPO_ROOT = r'c:\Users\23093\Desktop\PA负延迟'
IN_JSON = os.path.join(REPO_ROOT, 'virtuoso', 'signoff-data', 'scheme1_rf_polished.json')
OUT_IL = os.path.join(REPO_ROOT, 'virtuoso', 'scripts', '08_build_pa_ngd_scheme1.il')


def fmt_val(val):
    """Format floating value cleanly for Spectre with 10-digit precision (essential for high-Q RF resonators!)."""
    if abs(val) < 1e-18:
        return "1e-18"
    return f"{val:.10g}"


def emit_1port_load_skill(cell_name, title_str, elements):
    """Emit SKILL code for a 1-port passive Brune RF Bandpass load (pin PORT)."""
    lines = []
    lines.append(f'  ;; 1-Port Passive Brune RF Load: {cell_name}')
    lines.append('  let((cv mBrune x idx inst)')
    lines.append(f'    cv = dbOpenCellViewByType(libName "{cell_name}" "schematic" "schematic" "w")')
    lines.append('    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")')
    lines.append('    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")')
    lines.append('    x = 0.0')
    lines.append('    idx = 0')

    r_idx = 0
    b_idx = 0
    for el in elements:
        etype = el['type']
        if etype == 'R_ser':
            r_idx += 1
            rval = fmt_val(el['R'])
            # Wire from x to x+0.25, place horizontal res (R90: PLUS=(x+0.25,0), MINUS=(x+0.625,0))
            lines.append(f'    s1Wire(cv list(x:0.0 (x + 0.25):0.0))')
            lines.append(f'    s1Inst(cv "analogLib" "res" "Rser{r_idx}" (x + 0.25):0.0 "R90" \'(("r" "{rval}") ("isnoisy" "yes")))')
            lines.append('    x = x + 0.625')
        elif etype == 'brune_bp':
            b_idx += 1
            Lp = fmt_val(el['Lp_bp'])
            Cp = fmt_val(el['Cp_bp'])
            L2 = fmt_val(el['L2_bp'])
            C2 = fmt_val(el['C2_bp'])
            nr = fmt_val(el['n'])
            # s1_brune_bp_stage symbol: IN=(-0.25,0), OUT=(1.75,0)
            lines.append(f'    s1Wire(cv list(x:0.0 (x + 0.25):0.0))')
            lines.append(f'    inst = dbCreateInst(cv mBrune "B{b_idx}" (x + 0.5):0.0 "R0" 1)')
            lines.append(f'    dbReplaceProp(inst "Lp" "string" "{Lp}")')
            lines.append(f'    dbReplaceProp(inst "Cp" "string" "{Cp}")')
            lines.append(f'    dbReplaceProp(inst "L2" "string" "{L2}")')
            lines.append(f'    dbReplaceProp(inst "C2" "string" "{C2}")')
            lines.append(f'    dbReplaceProp(inst "n"  "string" "{nr}")')
            lines.append('    x = x + 2.25')
        elif etype == 'R_end':
            rval = fmt_val(el['R'])
            # Vertical resistor to GND: PLUS=(x+0.375,0), MINUS=(x+0.375,-0.375)
            lines.append('    s1Wire(cv list(x:0.0 (x + 0.375):0.0))')
            lines.append(f'    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" \'(("r" "{rval}") ("isnoisy" "yes")))')
            lines.append('    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)')
            lines.append('    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))')

    lines.append('    dbClose(mBrune)')
    lines.append(f'    s1CheckSave(cv "{cell_name}")')
    lines.append(f'    s1Make1PinSymbol(libName "{cell_name}" "{title_str}")')
    lines.append('  )')
    return '\n'.join(lines)


def emit_2sec_top_skill(cell_name, title_str, design_dict, load1_cell, load2_cell):
    """Emit SKILL for a 2-section Direct-RF Passive Reflection + 2-MMIC NGD top cell."""
    f0 = design_dict['f0_Hz']
    td_qw = fmt_val(1.0 / (4.0 * f0))
    sec1 = design_dict['sections'][0]
    sec2 = design_dict['sections'][1]
    # MMIC egain2 = 2 * gain_lin * gamma_sign (so into 50 Ohm load, S21 = gamma_sign * gain_lin!)
    eg1 = fmt_val(2.0 * sec1['mmic_gain_lin'] * sec1['gamma_sign'])
    eg2 = fmt_val(2.0 * sec2['mmic_gain_lin'] * sec2['gamma_sign'])

    return f'''  ;; Top-level Direct-RF Scheme 1 Cell: {cell_name}
  ;; 2 x Physical lambda/4 Coupled-Line 90-deg Hybrids + ONLY 2 x 50-ohm MMICs!
  let((cv mHyb mMmic mL1 mL2 inst)
    cv = dbOpenCellViewByType(libName "{cell_name}" "schematic" "schematic" "w")
    mHyb  = dbOpenCellViewByType(libName "s1_hybrid_90_qwave" "symbol" nil "r")
    mMmic = dbOpenCellViewByType(libName "s1_mmic_50ohm_ideal" "symbol" nil "r")
    mL1   = dbOpenCellViewByType(libName "{load1_cell}" "symbol" nil "r")
    mL2   = dbOpenCellViewByType(libName "{load2_cell}" "symbol" nil "r")

    s1AddPin(cv "IN" "input" 0.0:0.25 "R0")
    s1AddPin(cv "OUT" "output" 14.0:-0.25 "R0")

    ;; Section 1: Hybrid #1 at (1.0, 0.0) -> IN=(0.75,0.25), CPL=(0.75,-0.25), THRU=(2.75,0.25), ISO=(2.75,-0.25)
    inst = dbCreateInst(cv mHyb "HYB1" 1.0:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "{td_qw}")
    s1Wire(cv list(0.0:0.25 0.75:0.25) "IN" 0.375:0.3125)

    ;; Identical 1-port passive loads ZL1A (on CPL) & ZL1B (on THRU)
    ;; 1-pin load symbol: PORT=(0.0, 0.25) relative to inst origin
    dbCreateInst(cv mL1 "ZL1_CPL"  0.75:-1.25 "R0" 1)
    s1Wire(cv list(0.75:-0.25 0.75:-1.0))
    dbCreateInst(cv mL1 "ZL1_THRU" 3.25:0.75 "R0" 1)
    s1Wire(cv list(2.75:0.25 3.25:0.25 3.25:1.0))

    ;; MMIC #1 at (4.25, -0.25) -> IN=(4.0,-0.25), OUT=(6.0,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC1" 4.25:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "{eg1}")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(2.75:-0.25 4.0:-0.25) "SEC1_OUT" 3.375:-0.1875)

    ;; Section 2: Hybrid #2 at (7.5, 0.0) -> IN=(7.25,0.25), CPL=(7.25,-0.25), THRU=(9.25,0.25), ISO=(9.25,-0.25)
    inst = dbCreateInst(cv mHyb "HYB2" 7.5:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "{td_qw}")
    s1Wire(cv list(6.0:-0.25 6.625:-0.25 6.625:0.25 7.25:0.25) "MID" 6.625:0.3125)

    ;; Identical 1-port passive loads ZL2A (on CPL) & ZL2B (on THRU)
    dbCreateInst(cv mL2 "ZL2_CPL"  7.25:-1.25 "R0" 1)
    s1Wire(cv list(7.25:-0.25 7.25:-1.0))
    dbCreateInst(cv mL2 "ZL2_THRU" 9.75:0.75 "R0" 1)
    s1Wire(cv list(9.25:0.25 9.75:0.25 9.75:1.0))

    ;; MMIC #2 at (10.75, -0.25) -> IN=(10.5,-0.25), OUT=(12.5,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC2" 10.75:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "{eg2}")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(9.25:-0.25 10.5:-0.25) "SEC2_OUT" 9.875:-0.1875)
    s1Wire(cv list(12.5:-0.25 14.0:-0.25) "OUT" 13.25:-0.1875)

    dbClose(mHyb) dbClose(mMmic) dbClose(mL1) dbClose(mL2)
    s1CheckSave(cv "{cell_name}")
    s1Make2PinSymbol(libName "{cell_name}" "{title_str}")
  )'''


def emit_passive_bessel4_skill(cell_name, title_str, b4):
    """Emit SKILL for 100% PASSIVE 4th-order doubly-terminated Bessel RF BPF."""
    L1, C1 = fmt_val(b4['L1_s']), fmt_val(b4['C1_s'])
    L2, C2 = fmt_val(b4['L2_p']), fmt_val(b4['C2_p'])
    L3, C3 = fmt_val(b4['L3_s']), fmt_val(b4['C3_s'])
    L4, C4 = fmt_val(b4['L4_p']), fmt_val(b4['C4_p'])
    return f'''  ;; 100% PASSIVE 4th-order Doubly-Terminated Bessel RF Extraction BPF: {cell_name}
  let((cv)
    cv = dbOpenCellViewByType(libName "{cell_name}" "schematic" "schematic" "w")
    s1AddPin(cv "IN" "input" 0.0:0.0 "R0")
    s1AddPin(cv "OUT" "output" 6.5:0.0 "R0")

    ;; Series resonator 1: L1 + C1 (R90: PLUS=(x,0), MINUS=(x+0.375,0))
    s1Inst(cv "analogLib" "ind" "L1" 0.375:0.0 "R90" \'(("l" "{L1}")))
    s1Inst(cv "analogLib" "cap" "C1" 1.0:0.0   "R90" \'(("c" "{C1}")))
    s1Inst(cv "analogLib" "res" "Rb1" 1.0:0.5  "R90" \'(("r" "10M") ("isnoisy" "no")))
    s1Wire(cv list(0.0:0.0 0.375:0.0) "IN" 0.1875:0.0625)
    s1Wire(cv list(0.75:0.0 1.0:0.0))
    s1Wire(cv list(1.0:0.0 1.0:0.5))
    s1Wire(cv list(1.375:0.0 1.375:0.5))
    s1Wire(cv list(1.375:0.0 2.75:0.0) "N1" 1.6875:0.0625)

    ;; Shunt resonator 2: L2 || C2 to GND at x=2.0 and x=2.5
    s1Inst(cv "analogLib" "ind" "L2" 2.0:-0.25 "R0" \'(("l" "{L2}")))
    s1Inst(cv "analogLib" "cap" "C2" 2.5:-0.25 "R0" \'(("c" "{C2}")))
    s1Inst(cv "analogLib" "gnd" "G2a" 2.0:-0.875 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G2b" 2.5:-0.875 "R0" nil)
    s1Wire(cv list(2.0:0.0 2.0:-0.25))
    s1Wire(cv list(2.5:0.0 2.5:-0.25))
    s1Wire(cv list(2.0:-0.625 2.0:-0.875))
    s1Wire(cv list(2.5:-0.625 2.5:-0.875))

    ;; Series resonator 3: L3 + C3
    s1Inst(cv "analogLib" "ind" "L3" 2.75:0.0  "R90" \'(("l" "{L3}")))
    s1Inst(cv "analogLib" "cap" "C3" 3.375:0.0 "R90" \'(("c" "{C3}")))
    s1Inst(cv "analogLib" "res" "Rb3" 3.375:0.5 "R90" \'(("r" "10M") ("isnoisy" "no")))
    s1Wire(cv list(3.125:0.0 3.375:0.0))
    s1Wire(cv list(3.375:0.0 3.375:0.5))
    s1Wire(cv list(3.75:0.0 3.75:0.5))
    s1Wire(cv list(3.75:0.0 6.5:0.0) "OUT" 6.0:0.0625)

    ;; Shunt resonator 4: L4 || C4 to GND at x=4.5 and x=5.0
    s1Inst(cv "analogLib" "ind" "L4" 4.5:-0.25 "R0" \'(("l" "{L4}")))
    s1Inst(cv "analogLib" "cap" "C4" 5.0:-0.25 "R0" \'(("c" "{C4}")))
    s1Inst(cv "analogLib" "gnd" "G4a" 4.5:-0.875 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G4b" 5.0:-0.875 "R0" nil)
    s1Wire(cv list(4.5:0.0 4.5:-0.25))
    s1Wire(cv list(5.0:0.0 5.0:-0.25))
    s1Wire(cv list(4.5:-0.625 4.5:-0.875))
    s1Wire(cv list(5.0:-0.625 5.0:-0.875))

    s1CheckSave(cv "{cell_name}")
    s1Make2PinSymbol(libName "{cell_name}" "{title_str}")
  )'''


def build_skill():
    with open(IN_JSON, 'r', encoding='utf-8') as f:
        d = json.load(f)

    header = r'''
;; ============================================================================
;; 08_build_pa_ngd_scheme1.il — Direct-RF Scheme 1 Ideal Verification in PA_NGD
;; Architecture: 2-Section Passive Reflection-Type Brune GN-BSF + ONLY 2 MMICs
;;   - ZERO op-amps, ZERO I/Q mixers, ZERO PLL!
;;   - 100% passive physical lambda/4 coupled-line 90-deg hybrids (tline + xfmr)
;;   - 100% passive Brune RF bandpass reflection loads (positive R, L, C, xfmr)
;;   - 100% passive 4th-order Bessel RF extraction filter
;;   - ONLY 2 x 50-ohm wideband RF MMIC gain blocks (NF = 2.50 dB)
;; ============================================================================

paS1BuildLog = ""

let((libName)
  libName = "PA_NGD"

  procedure(s1AddPin(cv pinName dir xy orient)
    let((mPin net inst)
      mPin = dbOpenCellViewByType("basic"
        cond((dir == "input" "ipin") (dir == "output" "opin") (t "iopin"))
        "symbol" nil "r")
      net = dbMakeNet(cv pinName)
      dbCreateTerm(net pinName dir)
      inst = schCreatePin(cv mPin pinName dir nil xy orient)
      dbClose(mPin)
      inst
    )
  )

  procedure(s1Wire(cv pts @optional (label nil) (lxy nil))
    let((w)
      w = schCreateWire(cv "draw" "full" pts 0.0625 0.0625 0.0)
      when(and(label w)
        schCreateWireLabel(cv car(w) (if lxy lxy car(pts)) label "lowerCenter" "R0" "euroStyle" 0.0625 nil)
      )
      w
    )
  )

  procedure(s1Inst(cv lib cell instName xy orient props)
    let((m inst)
      m = dbOpenCellViewByType(lib cell "symbol" nil "r")
      inst = dbCreateInst(cv m instName xy orient 1)
      foreach(pr props
        dbReplaceProp(inst car(pr) "string" cadr(pr))
      )
      dbClose(m)
      inst
    )
  )

  procedure(s1CheckSave(cv tag)
    let((res)
      res = schCheck(cv)
      dbSave(cv)
      dbClose(cv)
      paS1BuildLog = strcat(paS1BuildLog sprintf(nil "[PA_NGD-S1] %-28s -> schCheck: %L\n" tag res))
      res
    )
  )

  procedure(s1Make2PinSymbol(lib cell titleStr)
    let((cv netIn netOut pinIn pinOut)
      cv = dbOpenCellViewByType(lib cell "symbol" "schematicSymbol" "w")
      dbCreateRect(cv '("device" "drawing") list(0.0:-0.375 1.5:0.375))
      dbCreateLine(cv '("pin" "drawing") list(-0.25:0.0 0.0:0.0))
      dbCreateLine(cv '("pin" "drawing") list(1.5:0.0 1.75:0.0))
      netIn = dbMakeNet(cv "IN") dbCreateTerm(netIn "IN" "input")
      pinIn = dbCreateRect(cv '("pin" "drawing") list(-0.275:-0.025 -0.225:0.025))
      dbCreatePin(netIn pinIn)
      netOut = dbMakeNet(cv "OUT") dbCreateTerm(netOut "OUT" "output")
      pinOut = dbCreateRect(cv '("pin" "drawing") list(1.725:-0.025 1.775:0.025))
      dbCreatePin(netOut pinOut)
      dbCreateLabel(cv '("pin" "label") 0.0625:0.0 "IN" "centerLeft" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("pin" "label") 1.4375:0.0 "OUT" "centerRight" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("device" "label") 0.75:0.125 titleStr "centerCenter" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("annotate" "drawing7") 0.75:0.4375 "cdsName()" "lowerCenter" "R0" "euroStyle" 0.0625)
      dbCreateRect(cv '("instance" "drawing") list(-0.25:-0.375 1.75:0.5))
      dbSave(cv) dbClose(cv) t
    )
  )

  procedure(s1Make1PinSymbol(lib cell titleStr)
    let((cv netP pinP)
      cv = dbOpenCellViewByType(lib cell "symbol" "schematicSymbol" "w")
      dbCreateRect(cv '("device" "drawing") list(-0.5:-0.375 0.5:0.0))
      dbCreateLine(cv '("pin" "drawing") list(0.0:0.0 0.0:0.25))
      netP = dbMakeNet(cv "PORT") dbCreateTerm(netP "PORT" "inputOutput")
      pinP = dbCreateRect(cv '("pin" "drawing") list(-0.025:0.225 0.025:0.275))
      dbCreatePin(netP pinP)
      dbCreateLabel(cv '("device" "label") 0.0:-0.1875 titleStr "centerCenter" "R0" "euroStyle" 0.05)
      dbCreateLabel(cv '("annotate" "drawing7") 0.0:-0.4375 "cdsName()" "upperCenter" "R0" "euroStyle" 0.05)
      dbCreateRect(cv '("instance" "drawing") list(-0.5:-0.5 0.5:0.25))
      dbSave(cv) dbClose(cv) t
    )
  )

  procedure(s1Make4PinHybridSymbol(lib cell titleStr)
    let((cv n1 n2 n3 n4 p1 p2 p3 p4)
      cv = dbOpenCellViewByType(lib cell "symbol" "schematicSymbol" "w")
      dbCreateRect(cv '("device" "drawing") list(0.0:-0.5 1.5:0.5))
      dbCreateLine(cv '("pin" "drawing") list(-0.25:0.25 0.0:0.25))
      dbCreateLine(cv '("pin" "drawing") list(-0.25:-0.25 0.0:-0.25))
      dbCreateLine(cv '("pin" "drawing") list(1.5:0.25 1.75:0.25))
      dbCreateLine(cv '("pin" "drawing") list(1.5:-0.25 1.75:-0.25))
      n1 = dbMakeNet(cv "IN")   dbCreateTerm(n1 "IN"   "inputOutput")
      p1 = dbCreateRect(cv '("pin" "drawing") list(-0.275:0.225 -0.225:0.275)) dbCreatePin(n1 p1)
      n2 = dbMakeNet(cv "CPL")  dbCreateTerm(n2 "CPL"  "inputOutput")
      p2 = dbCreateRect(cv '("pin" "drawing") list(-0.275:-0.275 -0.225:-0.225)) dbCreatePin(n2 p2)
      n3 = dbMakeNet(cv "THRU") dbCreateTerm(n3 "THRU" "inputOutput")
      p3 = dbCreateRect(cv '("pin" "drawing") list(1.725:0.225 1.775:0.275)) dbCreatePin(n3 p3)
      n4 = dbMakeNet(cv "ISO")  dbCreateTerm(n4 "ISO"  "inputOutput")
      p4 = dbCreateRect(cv '("pin" "drawing") list(1.725:-0.275 1.775:-0.225)) dbCreatePin(n4 p4)
      dbCreateLabel(cv '("pin" "label") 0.0625:0.25  "IN"   "centerLeft"  "R0" "euroStyle" 0.05)
      dbCreateLabel(cv '("pin" "label") 0.0625:-0.25 "CPL"  "centerLeft"  "R0" "euroStyle" 0.05)
      dbCreateLabel(cv '("pin" "label") 1.4375:0.25  "THRU" "centerRight" "R0" "euroStyle" 0.05)
      dbCreateLabel(cv '("pin" "label") 1.4375:-0.25 "ISO"  "centerRight" "R0" "euroStyle" 0.05)
      dbCreateLabel(cv '("device" "label") 0.75:0.0 titleStr "centerCenter" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("annotate" "drawing7") 0.75:0.5625 "cdsName()" "lowerCenter" "R0" "euroStyle" 0.0625)
      dbCreateRect(cv '("instance" "drawing") list(-0.25:-0.5 1.75:0.625))
      dbSave(cv) dbClose(cv) t
    )
  )

  ;; ==========================================================================
  ;; CELL 1: s1_hybrid_90_qwave (Exact Passive TEM lambda/4 3-dB Coupled-Line Hybrid)
  ;;   Even/Odd mode decomposition: Z0e = 120.710678 Ohm, Z0o = 20.710678 Ohm
  ;;   100% passive, reciprocal, lossless, causal; S11=0, S41=0, exact 90 deg at all freq!
  ;; ==========================================================================
  let((cv cellId cdf)
    cv = dbOpenCellViewByType(libName "s1_hybrid_90_qwave" "schematic" "schematic" "w")
    s1AddPin(cv "IN"   "inputOutput" 0.0:1.5   "R0")
    s1AddPin(cv "CPL"  "inputOutput" 0.0:0.5   "R0")
    s1AddPin(cv "THRU" "inputOutput" 6.0:1.5   "R0")
    s1AddPin(cv "ISO"  "inputOutput" 6.0:0.5   "R0")

    ;; Left Balun (IN, CPL) -> (NE_L, NO_L): n1=sqrt(2), n2=1
    s1Inst(cv "analogLib" "xfmr" "Xe1" 1.5:1.5   "R0" '(("n1" "1.41421356") ("n2" "1")))
    s1Inst(cv "analogLib" "xfmr" "Xe2" 1.5:0.5   "R0" '(("n1" "1.41421356") ("n2" "1")))
    s1Inst(cv "analogLib" "xfmr" "Xo1" 1.5:-0.75 "R0" '(("n1" "1.41421356") ("n2" "1")))
    s1Inst(cv "analogLib" "xfmr" "Xo2" 1.5:-1.75 "R0" '(("n1" "1.41421356") ("n2" "1")))
    s1Inst(cv "analogLib" "gnd"  "GL1" 1.375:1.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GL2" 1.375:0.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GL3" 1.625:0.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GL4" 1.375:-1.25 "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GL5" 1.375:-2.25 "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GL6" 2.0:-1.75   "R0" nil)

    ;; Connect IN & CPL to Left Balun primaries
    s1Wire(cv list(0.0:1.5 1.375:1.5) "IN" 0.375:1.5625)
    s1Wire(cv list(0.5:1.5 0.5:-0.75 1.375:-0.75))
    s1Wire(cv list(0.0:0.5 1.375:0.5) "CPL" 0.375:0.5625)
    s1Wire(cv list(0.75:0.5 0.75:-1.75 1.375:-1.75))
    ;; Primary grounds
    s1Wire(cv list(1.375:1.125 1.375:1.0))
    s1Wire(cv list(1.375:0.125 1.375:0.0))
    s1Wire(cv list(1.375:-1.125 1.375:-1.25))
    s1Wire(cv list(1.375:-2.125 1.375:-2.25))
    ;; Even sum stack: Xe1(S-)->Xe2(S+), Xe2(S-)->GND
    s1Wire(cv list(1.625:1.125 1.625:0.5))
    s1Wire(cv list(1.625:0.125 1.625:0.0))
    ;; Odd diff stack: Xo1(S-)->Xo2(S-), Xo2(S+)->GND
    s1Wire(cv list(1.625:-1.125 1.875:-1.125 1.875:-2.125 1.625:-2.125))
    s1Wire(cv list(1.625:-1.75 2.0:-1.75))

    ;; Even & Odd quarter-wave transmission lines (clear default nl=0.25 so Spectre uses td cleanly!)
    s1Inst(cv "analogLib" "tline" "Teven" 3.0:1.5   "R0" '(("zo" "120.710678") ("td" "pPar(\"td\")") ("nl" "")))
    s1Inst(cv "analogLib" "tline" "Todd"  3.0:-0.75 "R0" '(("zo" "20.710678")  ("td" "pPar(\"td\")") ("nl" "")))
    s1Inst(cv "analogLib" "gnd" "GT1" 2.75:1.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd" "GT2" 3.25:1.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd" "GT3" 2.75:-1.25 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "GT4" 3.25:-1.25 "R0" nil)
    s1Wire(cv list(1.625:1.5   2.75:1.5)   "NE_L" 2.1875:1.5625)
    s1Wire(cv list(1.625:-0.75 2.75:-0.75) "NO_L" 2.1875:-0.6875)
    s1Wire(cv list(2.75:1.125  2.75:1.0))
    s1Wire(cv list(3.25:1.125  3.25:1.0))
    s1Wire(cv list(2.75:-1.125 2.75:-1.25))
    s1Wire(cv list(3.25:-1.125 3.25:-1.25))

    ;; Right Balun (NE_R, NO_R) -> (THRU, ISO): n1=1, n2=sqrt(2)
    s1Inst(cv "analogLib" "xfmr" "Xe3" 4.5:1.5   "R0" '(("n1" "1") ("n2" "1.41421356")))
    s1Inst(cv "analogLib" "xfmr" "Xe4" 4.5:0.5   "R0" '(("n1" "1") ("n2" "1.41421356")))
    s1Inst(cv "analogLib" "xfmr" "Xo3" 4.5:-0.75 "R0" '(("n1" "1") ("n2" "1.41421356")))
    s1Inst(cv "analogLib" "xfmr" "Xo4" 4.5:-1.75 "R0" '(("n1" "1") ("n2" "1.41421356")))
    s1Inst(cv "analogLib" "gnd"  "GR1" 4.625:1.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GR2" 4.625:0.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GR3" 4.375:0.0   "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GR4" 4.625:-1.25 "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GR5" 4.625:-2.25 "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "GR6" 4.0:-1.75   "R0" nil)

    ;; Connect tlines to Right Balun primaries
    s1Wire(cv list(3.25:1.5   4.375:1.5)   "NE_R" 3.8125:1.5625)
    s1Wire(cv list(3.25:-0.75 4.375:-0.75) "NO_R" 3.8125:-0.6875)
    s1Wire(cv list(4.375:1.125 4.375:0.5))
    s1Wire(cv list(4.375:0.125 4.375:0.0))
    s1Wire(cv list(4.375:-1.125 4.125:-1.125 4.125:-2.125 4.375:-2.125))
    s1Wire(cv list(4.375:-1.75 4.0:-1.75))
    ;; Secondary grounds & THRU/ISO outputs
    s1Wire(cv list(4.625:1.125 4.625:1.0))
    s1Wire(cv list(4.625:0.125 4.625:0.0))
    s1Wire(cv list(4.625:-1.125 4.625:-1.25))
    s1Wire(cv list(4.625:-2.125 4.625:-2.25))
    s1Wire(cv list(4.625:1.5 6.0:1.5) "THRU" 5.625:1.5625)
    s1Wire(cv list(4.625:-0.75 5.5:-0.75 5.5:1.5))
    s1Wire(cv list(4.625:0.5 6.0:0.5) "ISO" 5.625:0.5625)
    s1Wire(cv list(4.625:-1.75 5.25:-1.75 5.25:0.5))

    s1CheckSave(cv "s1_hybrid_90_qwave")
    s1Make4PinHybridSymbol(libName "s1_hybrid_90_qwave" "90d Hybrid")
    cellId = ddGetObj(libName "s1_hybrid_90_qwave")
    cdf = cdfGetBaseCellCDF(cellId)
    unless(cdf cdf = cdfCreateBaseCellCDF(cellId))
    unless(cdfFindParamByName(cdf "td")
      cdfCreateParam(cdf ?name "td" ?prompt "td" ?type "string" ?defValue "71.494p" ?parseAsCEL "yes")
    )
    cdfSaveCDF(cdf)
  )

  ;; ==========================================================================
  ;; CELL 2: s1_mmic_50ohm_ideal (50-ohm Matched Wideband RF MMIC, NF=2.50 dB)
  ;;   S11=0, S22=0, S12=0, S21 = egain2 / 2, NF = 10*log10(1 + nf_rn/50)
  ;; ==========================================================================
  let((cv cellId cdf)
    cv = dbOpenCellViewByType(libName "s1_mmic_50ohm_ideal" "schematic" "schematic" "w")
    s1AddPin(cv "IN"  "input"  0.0:0.0 "R0")
    s1AddPin(cv "OUT" "output" 4.5:0.0 "R0")

    ;; Matched 50-ohm input termination (isnoisy=no; noise injected accurately via Rn_mmic!)
    s1Inst(cv "analogLib" "res" "Rin50" 0.5:0.0 "R0" '(("r" "50") ("isnoisy" "no")))
    s1Inst(cv "analogLib" "gnd" "G1"    0.5:-0.625 "R0" nil)
    s1Wire(cv list(0.0:0.0 1.25:0.0) "IN" 0.25:0.0625)
    s1Wire(cv list(0.5:-0.375 0.5:-0.625))

    ;; Calibrated equivalent input noise source: Rn_mmic -> E_noise (egain=0.5) in series with IN
    s1Inst(cv "analogLib" "res"  "Rn_mmic" 0.875:1.0 "R0" '(("r" "pPar(\"nf_rn\")") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd"  "G2"      0.875:0.375 "R0" nil)
    s1Inst(cv "analogLib" "vcvs" "E_noise" 1.5:0.375 "R0" '(("egain" "0.5")))
    s1Wire(cv list(0.875:1.0 1.25:1.0 1.25:0.25 1.375:0.25))
    s1Wire(cv list(0.875:0.625 0.875:0.375))
    s1Wire(cv list(1.375:0.125 1.125:0.125 1.125:0.375 0.875:0.375))
    ;; E_noise MINUS=(1.5,0.0) connects to IN; PLUS=(1.5,0.375) is VSENSE!
    s1Wire(cv list(1.25:0.0 1.5:0.0))

    ;; Unilateral wideband voltage amplifier E_amp (egain=egain2) + 50-ohm output resistor
    s1Inst(cv "analogLib" "vcvs" "E_amp" 2.75:0.0 "R0" '(("egain" "pPar(\"egain2\")")))
    s1Inst(cv "analogLib" "gnd"  "G3"    2.75:-0.625 "R0" nil)
    s1Inst(cv "analogLib" "gnd"  "G4"    2.375:-0.625 "R0" nil)
    s1Wire(cv list(1.5:0.375 2.25:0.375 2.25:-0.125 2.625:-0.125) "VSENSE" 1.875:0.4375)
    s1Wire(cv list(2.625:-0.25 2.375:-0.25 2.375:-0.625))
    s1Wire(cv list(2.75:-0.375 2.75:-0.625))

    s1Inst(cv "analogLib" "res" "Rout50" 3.25:0.0 "R90" '(("r" "50") ("isnoisy" "no")))
    s1Wire(cv list(2.75:0.0 3.25:0.0) "VDRV" 3.0:0.0625)
    s1Wire(cv list(3.625:0.0 4.5:0.0) "OUT" 4.125:0.0625)

    s1CheckSave(cv "s1_mmic_50ohm_ideal")
    s1Make2PinSymbol(libName "s1_mmic_50ohm_ideal" "MMIC 50ohm")
    cellId = ddGetObj(libName "s1_mmic_50ohm_ideal")
    cdf = cdfGetBaseCellCDF(cellId)
    unless(cdf cdf = cdfCreateBaseCellCDF(cellId))
    foreach(pSpec '(("egain2" "20") ("nf_rn" "38.914"))
      unless(cdfFindParamByName(cdf car(pSpec))
        cdfCreateParam(cdf ?name car(pSpec) ?prompt car(pSpec) ?type "string" ?defValue cadr(pSpec) ?parseAsCEL "yes")
      )
    )
    cdfSaveCDF(cdf)
  )

  ;; ==========================================================================
  ;; CELL 3: s1_brune_bp_stage (Exact RF Bandpass Rank-1 Brune Passive Section)
  ;;   xfmr(1:n) with series resonator (Lp, Cp) across primary & parallel (L2||C2) at common tap
  ;; ==========================================================================
  let((cv cellId cdf)
    cv = dbOpenCellViewByType(libName "s1_brune_bp_stage" "schematic" "schematic" "w")
    s1AddPin(cv "IN"  "inputOutput" 0.0:0.0 "R0")
    s1AddPin(cv "OUT" "inputOutput" 3.5:0.0 "R0")

    ;; Ideal transformer xfmr at (2.0, 0.0): P+=(1.875,0), P-=(1.875,-0.375), S+=(2.125,0), S-=(2.125,-0.375)
    s1Inst(cv "analogLib" "xfmr" "X1" 2.0:0.0 "R0" '(("n1" "1") ("n2" "pPar(\"n\")")))
    s1Wire(cv list(0.0:0.0 1.875:0.0) "IN" 0.375:0.0625)
    s1Wire(cv list(2.125:0.0 3.5:0.0) "OUT" 3.0:0.0625)
    ;; Common node CM connects P- and S-
    s1Wire(cv list(1.875:-0.375 2.125:-0.375) "CM" 2.0:-0.3125)

    ;; Series resonator Zp = s*Lp + 1/(s*Cp) in parallel with primary (IN to CM)
    ;; Use Rb=100G DC bleed (zero RF Q loading even for Cp ~ 3 fF at 3.5 GHz!)
    s1Inst(cv "analogLib" "ind" "Lp" 0.625:0.0   "R0" '(("l" "pPar(\"Lp\")")))
    s1Inst(cv "analogLib" "cap" "Cp" 0.625:-0.5  "R0" '(("c" "pPar(\"Cp\")")))
    s1Inst(cv "analogLib" "res" "Rb" 1.125:-0.5  "R0" '(("r" "100G") ("isnoisy" "no")))
    s1Wire(cv list(0.625:-0.375 0.625:-0.5))
    s1Wire(cv list(0.625:-0.5 1.125:-0.5))
    s1Wire(cv list(0.625:-0.875 1.125:-0.875))
    s1Wire(cv list(1.125:-0.875 1.625:-0.875 1.625:-0.375 1.875:-0.375))

    ;; Shunt parallel resonator Y2 = s*C2 + 1/(s*L2) from CM to GND
    s1Inst(cv "analogLib" "ind" "L2" 2.0:-0.75   "R0" '(("l" "pPar(\"L2\")")))
    s1Inst(cv "analogLib" "cap" "C2" 2.625:-0.75 "R0" '(("c" "pPar(\"C2\")")))
    s1Inst(cv "analogLib" "gnd" "G1" 2.0:-1.375  "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G2" 2.625:-1.375 "R0" nil)
    s1Wire(cv list(2.0:-0.375 2.0:-0.75))
    s1Wire(cv list(2.0:-0.625 2.625:-0.625 2.625:-0.75))
    s1Wire(cv list(2.0:-1.125 2.0:-1.375))
    s1Wire(cv list(2.625:-1.125 2.625:-1.375))

    s1CheckSave(cv "s1_brune_bp_stage")
    s1Make2PinSymbol(libName "s1_brune_bp_stage" "Brune BP")
    cellId = ddGetObj(libName "s1_brune_bp_stage")
    cdf = cdfGetBaseCellCDF(cellId)
    unless(cdf cdf = cdfCreateBaseCellCDF(cellId))
    foreach(pSpec '(("Lp" "1n") ("Cp" "1p") ("L2" "1n") ("C2" "1p") ("n" "1"))
      unless(cdfFindParamByName(cdf car(pSpec))
        cdfCreateParam(cdf ?name car(pSpec) ?prompt car(pSpec) ?type "string" ?defValue cadr(pSpec) ?parseAsCEL "yes")
      )
    )
    cdfSaveCDF(cdf)
  )
'''

    body_parts = [header]

    # Passive Bessel4 extraction filters
    body_parts.append(emit_passive_bessel4_skill('s1_ext_bessel4_bandA', 'Bessel4 RF A', d['s1_bessel4_bandA']))
    body_parts.append(emit_passive_bessel4_skill('s1_ext_bessel4_bandB', 'Bessel4 RF B', d['s1_bessel4_bandB']))

    # 1-port passive loads + top-level cells for 3 RF designs
    specs = [
        ('s1_cons12_bandA',    'S1 Cons12 3.5G', d['s1_cons12_bandA'],    's1_load_c12A_s1', 's1_load_c12A_s2'),
        ('s1_aggr16_bandA',    'S1 Aggr16 3.5G', d['s1_aggr16_bandA'],    's1_load_a16A_s1', 's1_load_a16A_s2'),
        ('s1_cons12_bandB',    'S1 Cons12 1.3G', d['s1_cons12_bandB_qw'], 's1_load_c12B_s1', 's1_load_c12B_s2'),
    ]
    for top_cell, title, dd, l1, l2 in specs:
        body_parts.append(emit_1port_load_skill(l1, l1, dd['sections'][0]['elements']))
        body_parts.append(emit_1port_load_skill(l2, l2, dd['sections'][1]['elements']))
        body_parts.append(emit_2sec_top_skill(top_cell, title, dd, l1, l2))

    # 50-ohm 2-port Testbenches (SP + Noise)
    tb_code = r'''
  procedure(s1Build2PortTB(tbName dutCell @optional (preCell nil))
    let((cv mDut mPre xDut xOut)
      cv = dbOpenCellViewByType(libName tbName "schematic" "schematic" "w")
      s1Inst(cv "analogLib" "port" "PORT1" 0.0:0.0 "R0" '(("num" "1") ("r" "50") ("srcType" "sine")))
      s1Inst(cv "analogLib" "gnd"  "GP1"   0.0:-0.75 "R0" nil)
      s1Wire(cv list(0.0:-0.5 0.0:-0.75))

      if(preCell then
        mPre = dbOpenCellViewByType(libName preCell "symbol" nil "r")
        dbCreateInst(cv mPre "I_EXT" 1.0:0.0 "R0" 1)
        dbClose(mPre)
        s1Wire(cv list(0.0:0.0 0.75:0.0) "VIN" 0.375:0.0625)
        s1Wire(cv list(2.75:0.0 3.25:0.0) "VMID" 3.0:0.0625)
        xDut = 3.5
      else
        s1Wire(cv list(0.0:0.0 0.75:0.0) "VIN" 0.375:0.0625)
        xDut = 1.0
      )

      mDut = dbOpenCellViewByType(libName dutCell "symbol" nil "r")
      dbCreateInst(cv mDut "I_DUT" xDut:0.0 "R0" 1)
      dbClose(mDut)
      xOut = xDut + 1.75

      s1Inst(cv "analogLib" "port" "PORT2" (xOut + 0.75):0.0 "R0" '(("num" "2") ("r" "50") ("srcType" "dc")))
      s1Inst(cv "analogLib" "gnd"  "GP2"   (xOut + 0.75):-0.75 "R0" nil)
      s1Wire(cv list(xOut:0.0 (xOut + 0.75):0.0) "VOUT" (xOut + 0.375):0.0625)
      s1Wire(cv list((xOut + 0.75):-0.5 (xOut + 0.75):-0.75))

      s1CheckSave(cv tbName)
    )
  )

  s1Build2PortTB("tb_s1_cons12_bandA"         "s1_cons12_bandA")
  s1Build2PortTB("tb_s1_cons12_cascade_bandA" "s1_cons12_bandA" "s1_ext_bessel4_bandA")
  s1Build2PortTB("tb_s1_aggr16_bandA"         "s1_aggr16_bandA")
  s1Build2PortTB("tb_s1_cons12_bandB"         "s1_cons12_bandB")
  s1Build2PortTB("tb_s1_cons12_cascade_bandB" "s1_cons12_bandB" "s1_ext_bessel4_bandB")

  let((fp)
    fp = outfile("/tmp/pa_ngd_scheme1_build.log" "w")
    fprintf(fp "%s" paS1BuildLog)
    close(fp)
  )
  'SCHEME1_BUILD_OK
)
'''
    body_parts.append(tb_code)

    os.makedirs(os.path.dirname(OUT_IL), exist_ok=True)
    with open(OUT_IL, 'w', encoding='utf-8') as f:
        f.write('\n'.join(body_parts))
    print(f'[GENERATED] {OUT_IL} ({len(body_parts)} blocks)')


if __name__ == '__main__':
    build_skill()
