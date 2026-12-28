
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

  ;; 100% PASSIVE 4th-order Doubly-Terminated Bessel RF Extraction BPF: s1_ext_bessel4_bandA
  let((cv)
    cv = dbOpenCellViewByType(libName "s1_ext_bessel4_bandA" "schematic" "schematic" "w")
    s1AddPin(cv "IN" "input" 0.0:0.0 "R0")
    s1AddPin(cv "OUT" "output" 6.5:0.0 "R0")

    ;; Series resonator 1: L1 + C1 (R90: PLUS=(x,0), MINUS=(x+0.375,0))
    s1Inst(cv "analogLib" "ind" "L1" 0.375:0.0 "R90" '(("l" "8.03079585e-08")))
    s1Inst(cv "analogLib" "cap" "C1" 1.0:0.0   "R90" '(("c" "2.57955033e-14")))
    s1Inst(cv "analogLib" "res" "Rb1" 1.0:0.5  "R90" '(("r" "10M") ("isnoisy" "no")))
    s1Wire(cv list(0.0:0.0 0.375:0.0) "IN" 0.1875:0.0625)
    s1Wire(cv list(0.75:0.0 1.0:0.0))
    s1Wire(cv list(1.0:0.0 1.0:0.5))
    s1Wire(cv list(1.375:0.0 1.375:0.5))
    s1Wire(cv list(1.375:0.0 2.75:0.0) "N1" 1.6875:0.0625)

    ;; Shunt resonator 2: L2 || C2 to GND at x=2.0 and x=2.5
    s1Inst(cv "analogLib" "ind" "L2" 2.0:-0.25 "R0" '(("l" "1.335895397e-10")))
    s1Inst(cv "analogLib" "cap" "C2" 2.5:-0.25 "R0" '(("c" "1.550708397e-11")))
    s1Inst(cv "analogLib" "gnd" "G2a" 2.0:-0.875 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G2b" 2.5:-0.875 "R0" nil)
    s1Wire(cv list(2.0:0.0 2.0:-0.25))
    s1Wire(cv list(2.5:0.0 2.5:-0.25))
    s1Wire(cv list(2.0:-0.625 2.0:-0.875))
    s1Wire(cv list(2.5:-0.625 2.5:-0.875))

    ;; Series resonator 3: L3 + C3
    s1Inst(cv "analogLib" "ind" "L3" 2.75:0.0  "R90" '(("l" "2.41071279e-08")))
    s1Inst(cv "analogLib" "cap" "C3" 3.375:0.0 "R90" '(("c" "8.593243532e-14")))
    s1Inst(cv "analogLib" "res" "Rb3" 3.375:0.5 "R90" '(("r" "10M") ("isnoisy" "no")))
    s1Wire(cv list(3.125:0.0 3.375:0.0))
    s1Wire(cv list(3.375:0.0 3.375:0.5))
    s1Wire(cv list(3.75:0.0 3.75:0.5))
    s1Wire(cv list(3.75:0.0 6.5:0.0) "OUT" 6.0:0.0625)

    ;; Shunt resonator 4: L4 || C4 to GND at x=4.5 and x=5.0
    s1Inst(cv "analogLib" "ind" "L4" 4.5:-0.25 "R0" '(("l" "6.189779564e-10")))
    s1Inst(cv "analogLib" "cap" "C4" 5.0:-0.25 "R0" '(("c" "3.34678188e-12")))
    s1Inst(cv "analogLib" "gnd" "G4a" 4.5:-0.875 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G4b" 5.0:-0.875 "R0" nil)
    s1Wire(cv list(4.5:0.0 4.5:-0.25))
    s1Wire(cv list(5.0:0.0 5.0:-0.25))
    s1Wire(cv list(4.5:-0.625 4.5:-0.875))
    s1Wire(cv list(5.0:-0.625 5.0:-0.875))

    s1CheckSave(cv "s1_ext_bessel4_bandA")
    s1Make2PinSymbol(libName "s1_ext_bessel4_bandA" "Bessel4 RF A")
  )
  ;; 100% PASSIVE 4th-order Doubly-Terminated Bessel RF Extraction BPF: s1_ext_bessel4_bandB
  let((cv)
    cv = dbOpenCellViewByType(libName "s1_ext_bessel4_bandB" "schematic" "schematic" "w")
    s1AddPin(cv "IN" "input" 0.0:0.0 "R0")
    s1AddPin(cv "OUT" "output" 6.5:0.0 "R0")

    ;; Series resonator 1: L1 + C1 (R90: PLUS=(x,0), MINUS=(x+0.375,0))
    s1Inst(cv "analogLib" "ind" "L1" 0.375:0.0 "R90" '(("l" "1.853260581e-08")))
    s1Inst(cv "analogLib" "cap" "C1" 1.0:0.0   "R90" '(("c" "1.155608741e-13")))
    s1Inst(cv "analogLib" "res" "Rb1" 1.0:0.5  "R90" '(("r" "10M") ("isnoisy" "no")))
    s1Wire(cv list(0.0:0.0 0.375:0.0) "IN" 0.1875:0.0625)
    s1Wire(cv list(0.75:0.0 1.0:0.0))
    s1Wire(cv list(1.0:0.0 1.0:0.5))
    s1Wire(cv list(1.375:0.0 1.375:0.5))
    s1Wire(cv list(1.375:0.0 2.75:0.0) "N1" 1.6875:0.0625)

    ;; Shunt resonator 2: L2 || C2 to GND at x=2.0 and x=2.5
    s1Inst(cv "analogLib" "ind" "L2" 2.0:-0.25 "R0" '(("l" "5.984657014e-10")))
    s1Inst(cv "analogLib" "cap" "C2" 2.5:-0.25 "R0" '(("c" "3.578557839e-12")))
    s1Inst(cv "analogLib" "gnd" "G2a" 2.0:-0.875 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G2b" 2.5:-0.875 "R0" nil)
    s1Wire(cv list(2.0:0.0 2.0:-0.25))
    s1Wire(cv list(2.5:0.0 2.5:-0.25))
    s1Wire(cv list(2.0:-0.625 2.0:-0.875))
    s1Wire(cv list(2.5:-0.625 2.5:-0.875))

    ;; Series resonator 3: L3 + C3
    s1Inst(cv "analogLib" "ind" "L3" 2.75:0.0  "R90" '(("l" "5.563183361e-09")))
    s1Inst(cv "analogLib" "cap" "C3" 3.375:0.0 "R90" '(("c" "3.849673807e-13")))
    s1Inst(cv "analogLib" "res" "Rb3" 3.375:0.5 "R90" '(("r" "10M") ("isnoisy" "no")))
    s1Wire(cv list(3.125:0.0 3.375:0.0))
    s1Wire(cv list(3.375:0.0 3.375:0.5))
    s1Wire(cv list(3.75:0.0 3.75:0.5))
    s1Wire(cv list(3.75:0.0 6.5:0.0) "OUT" 6.0:0.0625)

    ;; Shunt resonator 4: L4 || C4 to GND at x=4.5 and x=5.0
    s1Inst(cv "analogLib" "ind" "L4" 4.5:-0.25 "R0" '(("l" "2.772949722e-09")))
    s1Inst(cv "analogLib" "cap" "C4" 5.0:-0.25 "R0" '(("c" "7.7233428e-13")))
    s1Inst(cv "analogLib" "gnd" "G4a" 4.5:-0.875 "R0" nil)
    s1Inst(cv "analogLib" "gnd" "G4b" 5.0:-0.875 "R0" nil)
    s1Wire(cv list(4.5:0.0 4.5:-0.25))
    s1Wire(cv list(5.0:0.0 5.0:-0.25))
    s1Wire(cv list(4.5:-0.625 4.5:-0.875))
    s1Wire(cv list(5.0:-0.625 5.0:-0.875))

    s1CheckSave(cv "s1_ext_bessel4_bandB")
    s1Make2PinSymbol(libName "s1_ext_bessel4_bandB" "Bessel4 RF B")
  )
  ;; 1-Port Passive Brune RF Load: s1_load_c12A_s1
  let((cv mBrune x idx inst)
    cv = dbOpenCellViewByType(libName "s1_load_c12A_s1" "schematic" "schematic" "w")
    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")
    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")
    x = 0.0
    idx = 0
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser1" (x + 0.25):0.0 "R90" '(("r" "1.004559164") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B1" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.845126297e-07")
    dbReplaceProp(inst "Cp" "string" "1.12242253e-14")
    dbReplaceProp(inst "L2" "string" "1.829763741e-09")
    dbReplaceProp(inst "C2" "string" "1.13464546e-12")
    dbReplaceProp(inst "n"  "string" "0.810427354")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser2" (x + 0.25):0.0 "R90" '(("r" "21.92723016") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B2" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.831878898e-08")
    dbReplaceProp(inst "Cp" "string" "1.130789669e-13")
    dbReplaceProp(inst "L2" "string" "6.276860814e-10")
    dbReplaceProp(inst "C2" "string" "3.297067745e-12")
    dbReplaceProp(inst "n"  "string" "0.223014975")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser3" (x + 0.25):0.0 "R90" '(("r" "33.32239334") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B3" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.94853483e-08")
    dbReplaceProp(inst "Cp" "string" "1.063141154e-13")
    dbReplaceProp(inst "L2" "string" "6.262726644e-11")
    dbReplaceProp(inst "C2" "string" "3.306990255e-11")
    dbReplaceProp(inst "n"  "string" "0.5650398488")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.375):0.0))
    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" '(("r" "3.481661277") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)
    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))
    dbClose(mBrune)
    s1CheckSave(cv "s1_load_c12A_s1")
    s1Make1PinSymbol(libName "s1_load_c12A_s1" "s1_load_c12A_s1")
  )
  ;; 1-Port Passive Brune RF Load: s1_load_c12A_s2
  let((cv mBrune x idx inst)
    cv = dbOpenCellViewByType(libName "s1_load_c12A_s2" "schematic" "schematic" "w")
    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")
    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")
    x = 0.0
    idx = 0
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser1" (x + 0.25):0.0 "R90" '(("r" "0.143074374") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B1" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "3.374893422e-08")
    dbReplaceProp(inst "Cp" "string" "6.138148657e-14")
    dbReplaceProp(inst "L2" "string" "1.093242623e-09")
    dbReplaceProp(inst "C2" "string" "1.894905734e-12")
    dbReplaceProp(inst "n"  "string" "1.429036833")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser2" (x + 0.25):0.0 "R90" '(("r" "23.86476408") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B2" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "7.218839249e-09")
    dbReplaceProp(inst "Cp" "string" "2.869826209e-13")
    dbReplaceProp(inst "L2" "string" "1.465995465e-10")
    dbReplaceProp(inst "C2" "string" "1.413051261e-11")
    dbReplaceProp(inst "n"  "string" "1.199082121")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser3" (x + 0.25):0.0 "R90" '(("r" "16.55109772") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B3" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.248536211e-09")
    dbReplaceProp(inst "Cp" "string" "1.659210406e-12")
    dbReplaceProp(inst "L2" "string" "8.286072207e-12")
    dbReplaceProp(inst "C2" "string" "2.499779094e-10")
    dbReplaceProp(inst "n"  "string" "0.8073153716")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.375):0.0))
    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" '(("r" "0.5811835881") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)
    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))
    dbClose(mBrune)
    s1CheckSave(cv "s1_load_c12A_s2")
    s1Make1PinSymbol(libName "s1_load_c12A_s2" "s1_load_c12A_s2")
  )
  ;; Top-level Direct-RF Scheme 1 Cell: s1_cons12_bandA
  ;; 2 x Physical lambda/4 Coupled-Line 90-deg Hybrids + ONLY 2 x 50-ohm MMICs!
  let((cv mHyb mMmic mL1 mL2 inst)
    cv = dbOpenCellViewByType(libName "s1_cons12_bandA" "schematic" "schematic" "w")
    mHyb  = dbOpenCellViewByType(libName "s1_hybrid_90_qwave" "symbol" nil "r")
    mMmic = dbOpenCellViewByType(libName "s1_mmic_50ohm_ideal" "symbol" nil "r")
    mL1   = dbOpenCellViewByType(libName "s1_load_c12A_s1" "symbol" nil "r")
    mL2   = dbOpenCellViewByType(libName "s1_load_c12A_s2" "symbol" nil "r")

    s1AddPin(cv "IN" "input" 0.0:0.25 "R0")
    s1AddPin(cv "OUT" "output" 14.0:-0.25 "R0")

    ;; Section 1: Hybrid #1 at (1.0, 0.0) -> IN=(0.75,0.25), CPL=(0.75,-0.25), THRU=(2.75,0.25), ISO=(2.75,-0.25)
    inst = dbCreateInst(cv mHyb "HYB1" 1.0:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "7.14942596e-11")
    s1Wire(cv list(0.0:0.25 0.75:0.25) "IN" 0.375:0.3125)

    ;; Identical 1-port passive loads ZL1A (on CPL) & ZL1B (on THRU)
    ;; 1-pin load symbol: PORT=(0.0, 0.25) relative to inst origin
    dbCreateInst(cv mL1 "ZL1_CPL"  0.75:-1.25 "R0" 1)
    s1Wire(cv list(0.75:-0.25 0.75:-1.0))
    dbCreateInst(cv mL1 "ZL1_THRU" 3.25:0.75 "R0" 1)
    s1Wire(cv list(2.75:0.25 3.25:0.25 3.25:1.0))

    ;; MMIC #1 at (4.25, -0.25) -> IN=(4.0,-0.25), OUT=(6.0,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC1" 4.25:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "22.53863174")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(2.75:-0.25 4.0:-0.25) "SEC1_OUT" 3.375:-0.1875)

    ;; Section 2: Hybrid #2 at (7.5, 0.0) -> IN=(7.25,0.25), CPL=(7.25,-0.25), THRU=(9.25,0.25), ISO=(9.25,-0.25)
    inst = dbCreateInst(cv mHyb "HYB2" 7.5:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "7.14942596e-11")
    s1Wire(cv list(6.0:-0.25 6.625:-0.25 6.625:0.25 7.25:0.25) "MID" 6.625:0.3125)

    ;; Identical 1-port passive loads ZL2A (on CPL) & ZL2B (on THRU)
    dbCreateInst(cv mL2 "ZL2_CPL"  7.25:-1.25 "R0" 1)
    s1Wire(cv list(7.25:-0.25 7.25:-1.0))
    dbCreateInst(cv mL2 "ZL2_THRU" 9.75:0.75 "R0" 1)
    s1Wire(cv list(9.25:0.25 9.75:0.25 9.75:1.0))

    ;; MMIC #2 at (10.75, -0.25) -> IN=(10.5,-0.25), OUT=(12.5,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC2" 10.75:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "-20.57366563")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(9.25:-0.25 10.5:-0.25) "SEC2_OUT" 9.875:-0.1875)
    s1Wire(cv list(12.5:-0.25 14.0:-0.25) "OUT" 13.25:-0.1875)

    dbClose(mHyb) dbClose(mMmic) dbClose(mL1) dbClose(mL2)
    s1CheckSave(cv "s1_cons12_bandA")
    s1Make2PinSymbol(libName "s1_cons12_bandA" "S1 Cons12 3.5G")
  )
  ;; 1-Port Passive Brune RF Load: s1_load_a16A_s1
  let((cv mBrune x idx inst)
    cv = dbOpenCellViewByType(libName "s1_load_a16A_s1" "schematic" "schematic" "w")
    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")
    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")
    x = 0.0
    idx = 0
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser1" (x + 0.25):0.0 "R90" '(("r" "0.303123643") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B1" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "2.999103831e-08")
    dbReplaceProp(inst "Cp" "string" "6.90975858e-14")
    dbReplaceProp(inst "L2" "string" "9.801117874e-10")
    dbReplaceProp(inst "C2" "string" "2.113714517e-12")
    dbReplaceProp(inst "n"  "string" "1.416109175")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser2" (x + 0.25):0.0 "R90" '(("r" "15.5908907") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B2" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "6.035470805e-08")
    dbReplaceProp(inst "Cp" "string" "3.429736459e-14")
    dbReplaceProp(inst "L2" "string" "6.664835708e-10")
    dbReplaceProp(inst "C2" "string" "3.108216878e-12")
    dbReplaceProp(inst "n"  "string" "0.9246066215")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser3" (x + 0.25):0.0 "R90" '(("r" "27.63549798") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B3" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "5.212315571e-08")
    dbReplaceProp(inst "Cp" "string" "3.973072633e-14")
    dbReplaceProp(inst "L2" "string" "4.267749276e-10")
    dbReplaceProp(inst "C2" "string" "4.854038532e-12")
    dbReplaceProp(inst "n"  "string" "0.9868536738")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser4" (x + 0.25):0.0 "R90" '(("r" "3.895804992") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B4" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "7.820357737e-09")
    dbReplaceProp(inst "Cp" "string" "2.648963488e-13")
    dbReplaceProp(inst "L2" "string" "4.821721866e-11")
    dbReplaceProp(inst "C2" "string" "4.296357745e-11")
    dbReplaceProp(inst "n"  "string" "0.7909274701")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.375):0.0))
    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" '(("r" "0.9598993164") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)
    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))
    dbClose(mBrune)
    s1CheckSave(cv "s1_load_a16A_s1")
    s1Make1PinSymbol(libName "s1_load_a16A_s1" "s1_load_a16A_s1")
  )
  ;; 1-Port Passive Brune RF Load: s1_load_a16A_s2
  let((cv mBrune x idx inst)
    cv = dbOpenCellViewByType(libName "s1_load_a16A_s2" "schematic" "schematic" "w")
    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")
    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")
    x = 0.0
    idx = 0
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser1" (x + 0.25):0.0 "R90" '(("r" "0.1998857148") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B1" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "6.215779675e-07")
    dbReplaceProp(inst "Cp" "string" "3.332100194e-15")
    dbReplaceProp(inst "L2" "string" "6.260813483e-09")
    dbReplaceProp(inst "C2" "string" "3.308809349e-13")
    dbReplaceProp(inst "n"  "string" "1.009746426")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser2" (x + 0.25):0.0 "R90" '(("r" "36.06927024") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B2" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.753797448e-07")
    dbReplaceProp(inst "Cp" "string" "1.181199213e-14")
    dbReplaceProp(inst "L2" "string" "1.576837447e-09")
    dbReplaceProp(inst "C2" "string" "1.313758886e-12")
    dbReplaceProp(inst "n"  "string" "0.9444410657")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser3" (x + 0.25):0.0 "R90" '(("r" "1.051301353") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B3" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.00884088e-08")
    dbReplaceProp(inst "Cp" "string" "2.053193618e-13")
    dbReplaceProp(inst "L2" "string" "1.852476099e-10")
    dbReplaceProp(inst "C2" "string" "1.118279413e-11")
    dbReplaceProp(inst "n"  "string" "0.3390867816")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser4" (x + 0.25):0.0 "R90" '(("r" "16.09787136") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B4" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "8.964834447e-12")
    dbReplaceProp(inst "Cp" "string" "2.307187204e-10")
    dbReplaceProp(inst "L2" "string" "2.068278534e-12")
    dbReplaceProp(inst "C2" "string" "1.001594639e-09")
    dbReplaceProp(inst "n"  "string" "4.495009355")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.375):0.0))
    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" '(("r" "0.1949851145") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)
    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))
    dbClose(mBrune)
    s1CheckSave(cv "s1_load_a16A_s2")
    s1Make1PinSymbol(libName "s1_load_a16A_s2" "s1_load_a16A_s2")
  )
  ;; Top-level Direct-RF Scheme 1 Cell: s1_aggr16_bandA
  ;; 2 x Physical lambda/4 Coupled-Line 90-deg Hybrids + ONLY 2 x 50-ohm MMICs!
  let((cv mHyb mMmic mL1 mL2 inst)
    cv = dbOpenCellViewByType(libName "s1_aggr16_bandA" "schematic" "schematic" "w")
    mHyb  = dbOpenCellViewByType(libName "s1_hybrid_90_qwave" "symbol" nil "r")
    mMmic = dbOpenCellViewByType(libName "s1_mmic_50ohm_ideal" "symbol" nil "r")
    mL1   = dbOpenCellViewByType(libName "s1_load_a16A_s1" "symbol" nil "r")
    mL2   = dbOpenCellViewByType(libName "s1_load_a16A_s2" "symbol" nil "r")

    s1AddPin(cv "IN" "input" 0.0:0.25 "R0")
    s1AddPin(cv "OUT" "output" 14.0:-0.25 "R0")

    ;; Section 1: Hybrid #1 at (1.0, 0.0) -> IN=(0.75,0.25), CPL=(0.75,-0.25), THRU=(2.75,0.25), ISO=(2.75,-0.25)
    inst = dbCreateInst(cv mHyb "HYB1" 1.0:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "7.14942596e-11")
    s1Wire(cv list(0.0:0.25 0.75:0.25) "IN" 0.375:0.3125)

    ;; Identical 1-port passive loads ZL1A (on CPL) & ZL1B (on THRU)
    ;; 1-pin load symbol: PORT=(0.0, 0.25) relative to inst origin
    dbCreateInst(cv mL1 "ZL1_CPL"  0.75:-1.25 "R0" 1)
    s1Wire(cv list(0.75:-0.25 0.75:-1.0))
    dbCreateInst(cv mL1 "ZL1_THRU" 3.25:0.75 "R0" 1)
    s1Wire(cv list(2.75:0.25 3.25:0.25 3.25:1.0))

    ;; MMIC #1 at (4.25, -0.25) -> IN=(4.0,-0.25), OUT=(6.0,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC1" 4.25:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "-121.8370326")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(2.75:-0.25 4.0:-0.25) "SEC1_OUT" 3.375:-0.1875)

    ;; Section 2: Hybrid #2 at (7.5, 0.0) -> IN=(7.25,0.25), CPL=(7.25,-0.25), THRU=(9.25,0.25), ISO=(9.25,-0.25)
    inst = dbCreateInst(cv mHyb "HYB2" 7.5:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "7.14942596e-11")
    s1Wire(cv list(6.0:-0.25 6.625:-0.25 6.625:0.25 7.25:0.25) "MID" 6.625:0.3125)

    ;; Identical 1-port passive loads ZL2A (on CPL) & ZL2B (on THRU)
    dbCreateInst(cv mL2 "ZL2_CPL"  7.25:-1.25 "R0" 1)
    s1Wire(cv list(7.25:-0.25 7.25:-1.0))
    dbCreateInst(cv mL2 "ZL2_THRU" 9.75:0.75 "R0" 1)
    s1Wire(cv list(9.25:0.25 9.75:0.25 9.75:1.0))

    ;; MMIC #2 at (10.75, -0.25) -> IN=(10.5,-0.25), OUT=(12.5,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC2" 10.75:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "57.35034235")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(9.25:-0.25 10.5:-0.25) "SEC2_OUT" 9.875:-0.1875)
    s1Wire(cv list(12.5:-0.25 14.0:-0.25) "OUT" 13.25:-0.1875)

    dbClose(mHyb) dbClose(mMmic) dbClose(mL1) dbClose(mL2)
    s1CheckSave(cv "s1_aggr16_bandA")
    s1Make2PinSymbol(libName "s1_aggr16_bandA" "S1 Aggr16 3.5G")
  )
  ;; 1-Port Passive Brune RF Load: s1_load_c12B_s1
  let((cv mBrune x idx inst)
    cv = dbOpenCellViewByType(libName "s1_load_c12B_s1" "schematic" "schematic" "w")
    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")
    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")
    x = 0.0
    idx = 0
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser1" (x + 0.25):0.0 "R90" '(("r" "1.643376679") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B1" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "4.338581767e-08")
    dbReplaceProp(inst "Cp" "string" "4.936799116e-14")
    dbReplaceProp(inst "L2" "string" "8.689429105e-09")
    dbReplaceProp(inst "C2" "string" "2.520276988e-13")
    dbReplaceProp(inst "n"  "string" "0.8077672629")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser2" (x + 0.25):0.0 "R90" '(("r" "21.74170998") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B2" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "4.322767516e-09")
    dbReplaceProp(inst "Cp" "string" "4.958718836e-13")
    dbReplaceProp(inst "L2" "string" "2.918436002e-09")
    dbReplaceProp(inst "C2" "string" "7.334535347e-13")
    dbReplaceProp(inst "n"  "string" "0.229335994")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser3" (x + 0.25):0.0 "R90" '(("r" "33.31047353") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B3" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "4.481727286e-09")
    dbReplaceProp(inst "Cp" "string" "4.740717048e-13")
    dbReplaceProp(inst "L2" "string" "2.778111658e-10")
    dbReplaceProp(inst "C2" "string" "7.553013262e-12")
    dbReplaceProp(inst "n"  "string" "0.5597437603")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.375):0.0))
    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" '(("r" "3.436099238") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)
    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))
    dbClose(mBrune)
    s1CheckSave(cv "s1_load_c12B_s1")
    s1Make1PinSymbol(libName "s1_load_c12B_s1" "s1_load_c12B_s1")
  )
  ;; 1-Port Passive Brune RF Load: s1_load_c12B_s2
  let((cv mBrune x idx inst)
    cv = dbOpenCellViewByType(libName "s1_load_c12B_s2" "schematic" "schematic" "w")
    mBrune = dbOpenCellViewByType(libName "s1_brune_bp_stage" "symbol" nil "r")
    s1AddPin(cv "PORT" "inputOutput" 0.0:0.0 "R0")
    x = 0.0
    idx = 0
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser1" (x + 0.25):0.0 "R90" '(("r" "0.03134254747") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B1" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "7.769519544e-09")
    dbReplaceProp(inst "Cp" "string" "2.754963623e-13")
    dbReplaceProp(inst "L2" "string" "4.89748276e-09")
    dbReplaceProp(inst "C2" "string" "4.372785017e-13")
    dbReplaceProp(inst "n"  "string" "1.429036832")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser2" (x + 0.25):0.0 "R90" '(("r" "23.5749851") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B2" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "1.664070832e-09")
    dbReplaceProp(inst "Cp" "string" "1.288423399e-12")
    dbReplaceProp(inst "L2" "string" "6.561337664e-10")
    dbReplaceProp(inst "C2" "string" "3.262424191e-12")
    dbReplaceProp(inst "n"  "string" "1.190805955")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    s1Inst(cv "analogLib" "res" "Rser3" (x + 0.25):0.0 "R90" '(("r" "16.56963075") ("isnoisy" "yes")))
    x = x + 0.625
    s1Wire(cv list(x:0.0 (x + 0.25):0.0))
    inst = dbCreateInst(cv mBrune "B3" (x + 0.5):0.0 "R0" 1)
    dbReplaceProp(inst "Lp" "string" "2.889323151e-10")
    dbReplaceProp(inst "Cp" "string" "7.373798808e-12")
    dbReplaceProp(inst "L2" "string" "3.713504604e-11")
    dbReplaceProp(inst "C2" "string" "5.707073324e-11")
    dbReplaceProp(inst "n"  "string" "0.8153448329")
    x = x + 2.25
    s1Wire(cv list(x:0.0 (x + 0.375):0.0))
    s1Inst(cv "analogLib" "res" "Rend" (x + 0.375):0.0 "R0" '(("r" "0.5844040572") ("isnoisy" "yes")))
    s1Inst(cv "analogLib" "gnd" "Gend" (x + 0.375):-0.625 "R0" nil)
    s1Wire(cv list((x + 0.375):-0.375 (x + 0.375):-0.625))
    dbClose(mBrune)
    s1CheckSave(cv "s1_load_c12B_s2")
    s1Make1PinSymbol(libName "s1_load_c12B_s2" "s1_load_c12B_s2")
  )
  ;; Top-level Direct-RF Scheme 1 Cell: s1_cons12_bandB
  ;; 2 x Physical lambda/4 Coupled-Line 90-deg Hybrids + ONLY 2 x 50-ohm MMICs!
  let((cv mHyb mMmic mL1 mL2 inst)
    cv = dbOpenCellViewByType(libName "s1_cons12_bandB" "schematic" "schematic" "w")
    mHyb  = dbOpenCellViewByType(libName "s1_hybrid_90_qwave" "symbol" nil "r")
    mMmic = dbOpenCellViewByType(libName "s1_mmic_50ohm_ideal" "symbol" nil "r")
    mL1   = dbOpenCellViewByType(libName "s1_load_c12B_s1" "symbol" nil "r")
    mL2   = dbOpenCellViewByType(libName "s1_load_c12B_s2" "symbol" nil "r")

    s1AddPin(cv "IN" "input" 0.0:0.25 "R0")
    s1AddPin(cv "OUT" "output" 14.0:-0.25 "R0")

    ;; Section 1: Hybrid #1 at (1.0, 0.0) -> IN=(0.75,0.25), CPL=(0.75,-0.25), THRU=(2.75,0.25), ISO=(2.75,-0.25)
    inst = dbCreateInst(cv mHyb "HYB1" 1.0:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "7.2693157e-11")
    s1Wire(cv list(0.0:0.25 0.75:0.25) "IN" 0.375:0.3125)

    ;; Identical 1-port passive loads ZL1A (on CPL) & ZL1B (on THRU)
    ;; 1-pin load symbol: PORT=(0.0, 0.25) relative to inst origin
    dbCreateInst(cv mL1 "ZL1_CPL"  0.75:-1.25 "R0" 1)
    s1Wire(cv list(0.75:-0.25 0.75:-1.0))
    dbCreateInst(cv mL1 "ZL1_THRU" 3.25:0.75 "R0" 1)
    s1Wire(cv list(2.75:0.25 3.25:0.25 3.25:1.0))

    ;; MMIC #1 at (4.25, -0.25) -> IN=(4.0,-0.25), OUT=(6.0,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC1" 4.25:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "21.73490101")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(2.75:-0.25 4.0:-0.25) "SEC1_OUT" 3.375:-0.1875)

    ;; Section 2: Hybrid #2 at (7.5, 0.0) -> IN=(7.25,0.25), CPL=(7.25,-0.25), THRU=(9.25,0.25), ISO=(9.25,-0.25)
    inst = dbCreateInst(cv mHyb "HYB2" 7.5:0.0 "R0" 1)
    dbReplaceProp(inst "td" "string" "7.2693157e-11")
    s1Wire(cv list(6.0:-0.25 6.625:-0.25 6.625:0.25 7.25:0.25) "MID" 6.625:0.3125)

    ;; Identical 1-port passive loads ZL2A (on CPL) & ZL2B (on THRU)
    dbCreateInst(cv mL2 "ZL2_CPL"  7.25:-1.25 "R0" 1)
    s1Wire(cv list(7.25:-0.25 7.25:-1.0))
    dbCreateInst(cv mL2 "ZL2_THRU" 9.75:0.75 "R0" 1)
    s1Wire(cv list(9.25:0.25 9.75:0.25 9.75:1.0))

    ;; MMIC #2 at (10.75, -0.25) -> IN=(10.5,-0.25), OUT=(12.5,-0.25)
    inst = dbCreateInst(cv mMmic "MMIC2" 10.75:-0.25 "R0" 1)
    dbReplaceProp(inst "egain2" "string" "-19.64557089")
    dbReplaceProp(inst "nf_rn"  "string" "38.914")
    s1Wire(cv list(9.25:-0.25 10.5:-0.25) "SEC2_OUT" 9.875:-0.1875)
    s1Wire(cv list(12.5:-0.25 14.0:-0.25) "OUT" 13.25:-0.1875)

    dbClose(mHyb) dbClose(mMmic) dbClose(mL1) dbClose(mL2)
    s1CheckSave(cv "s1_cons12_bandB")
    s1Make2PinSymbol(libName "s1_cons12_bandB" "S1 Cons12 1.3G")
  )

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
