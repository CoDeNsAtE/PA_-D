;; ============================================================================
;; 06_build_pa_ngd_real.il — Realistic Hardware Cells for PA_NGD Library
;; Adds 11 engineering-grade cells (preserving all 9 original ideal cells):
;;   1. opamp_hs_macro        (3-pin LTC6409/LMH5401 class 10 GHz GBW, 1.1 nV/rtHz op-amp)
;;   2. ind_smd_220n          (2-pin SMD RF inductor: L + noisy ESR(QL=60) || Cpar=0.05pF)
;;   3. ngd_biquad_par_real   (Dual Parallel-RLC Active Inverting Biquad, unconditionally stable)
;;   4. ext_bpf_bessel4_real  (Realistic 4th-order Bessel extraction filter w/ opamp_hs_macro)
;;   5. ngd_cons_coeq12_real  (Pre-distorted & stage-ordered 6-stage Conservative, L0=220nH)
;;   6. ngd_aggr_pure16_real  (Pre-distorted & stage-ordered 8-stage Aggressive,   L0=220nH)
;;   7-9.  tb_ngd_cons_real, tb_ngd_cons_cascade_real, tb_ngd_aggr_real (50-ohm SP+Noise TBs)
;;   10-11. tb_stb_cons_real, tb_stb_aggr_real (Worst-case stage iprobe loop-stability STB TBs)
;; ============================================================================

paRealBuildLog = ""

let((libName)
  libName = "PA_NGD"

  procedure(prAddPin(cv pinName dir xy orient)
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

  procedure(prWire(cv pts @optional (label nil) (lxy nil))
    let((w)
      w = schCreateWire(cv "draw" "full" pts 0.0625 0.0625 0.0)
      when(and(label w)
        schCreateWireLabel(cv car(w) (if lxy lxy car(pts)) label "lowerCenter" "R0" "euroStyle" 0.0625 nil)
      )
      w
    )
  )

  procedure(prInst(cv lib cell instName xy orient props)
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

  procedure(prCheckSave(cv tag)
    let((res)
      res = schCheck(cv)
      dbSave(cv)
      dbClose(cv)
      paRealBuildLog = strcat(paRealBuildLog sprintf(nil "[PA_NGD] %s -> schCheck: %L\n" tag res))
      res
    )
  )

  procedure(prMake2PinSymbol(lib cell titleStr)
    let((cv netIn netOut pinFigIn pinFigOut)
      cv = dbOpenCellViewByType(lib cell "symbol" "schematicSymbol" "w")
      dbCreateRect(cv '("device" "drawing") list(0.0:-0.375 1.5:0.375))
      dbCreateLine(cv '("pin" "drawing") list(-0.25:0.0 0.0:0.0))
      dbCreateLine(cv '("pin" "drawing") list(1.5:0.0 1.75:0.0))
      netIn = dbMakeNet(cv "IN")
      dbCreateTerm(netIn "IN" "input")
      pinFigIn = dbCreateRect(cv '("pin" "drawing") list(-0.275:-0.025 -0.225:0.025))
      dbCreatePin(netIn pinFigIn)
      netOut = dbMakeNet(cv "OUT")
      dbCreateTerm(netOut "OUT" "output")
      pinFigOut = dbCreateRect(cv '("pin" "drawing") list(1.725:-0.025 1.775:0.025))
      dbCreatePin(netOut pinFigOut)
      dbCreateLabel(cv '("pin" "label") 0.0625:0.0 "IN" "centerLeft" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("pin" "label") 1.4375:0.0 "OUT" "centerRight" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("device" "label") 0.75:0.125 titleStr "centerCenter" "R0" "euroStyle" 0.0625)
      dbCreateLabel(cv '("annotate" "drawing7") 0.75:0.4375 "cdsName()" "lowerCenter" "R0" "euroStyle" 0.0625)
      dbCreateRect(cv '("instance" "drawing") list(-0.25:-0.375 1.75:0.5))
      dbSave(cv)
      dbClose(cv)
      t
    )
  )

  ;; ==========================================================================
  ;; CELL 1: opamp_hs_macro (3-pin LTC6409/LMH5401 class High-Speed Op-Amp)
  ;;   A0=2000 (66dB), GBW=10GHz (fp1=5MHz), fp2=12GHz, Cin=0.6pF, Rin=100k,
  ;;   Rout=3 Ohm, en=1.1 nV/rtHz (Rn_src=73 Ohm thermal noise buffered in series w/ INP)
  ;;   Symbol pins: INP=(-0.25, 0.25), INM=(-0.25, -0.25), OUT=(1.5, 0.0)
  ;; ==========================================================================
  let((cv)
    cv = dbOpenCellViewByType(libName "opamp_hs_macro" "schematic" "schematic" "w")
    prAddPin(cv "INP" "input"  0.0:0.25 "R0")
    prAddPin(cv "INM" "input"  0.0:-0.5 "R0")
    prAddPin(cv "OUT" "output" 7.25:0.0 "R0")

    ;; Input parasitics on INP (y=0.25) and INM (y=-0.5)
    prInst(cv "analogLib" "cap" "Cin_p" 0.375:0.25 "R0" '(("c" "0.6p")))
    prInst(cv "analogLib" "res" "Rin_p" 0.75:0.25  "R0" '(("r" "100k") ("isnoisy" "no")))
    prInst(cv "analogLib" "gnd" "Gp1"   0.375:-0.25 "R0" nil)
    prInst(cv "analogLib" "gnd" "Gp2"   0.75:-0.25  "R0" nil)
    prWire(cv list(0.0:0.25 1.25:0.25) "INP" 0.1875:0.3125)
    prWire(cv list(0.375:-0.125 0.375:-0.25))
    prWire(cv list(0.75:-0.125  0.75:-0.25))

    prInst(cv "analogLib" "cap" "Cin_m" 0.375:-0.5  "R0" '(("c" "0.6p")))
    prInst(cv "analogLib" "res" "Rin_m" 0.75:-0.5   "R0" '(("r" "100k") ("isnoisy" "no")))
    prInst(cv "analogLib" "gnd" "Gm1"   0.375:-1.0  "R0" nil)
    prInst(cv "analogLib" "gnd" "Gm2"   0.75:-1.0   "R0" nil)
    prWire(cv list(0.0:-0.5 2.0:-0.5 2.0:-0.25 2.125:-0.25) "INM" 0.1875:-0.4375)
    prWire(cv list(0.375:-0.875 0.375:-1.0))
    prWire(cv list(0.75:-0.875  0.75:-1.0))

    ;; Exact 1.1 nV/rtHz input voltage noise source: Rn_src=73 Ohm (isnoisy=yes) -> E_noise
    ;; E_noise at (1.5, 0.625) R0: PLUS=(1.5,0.625), MINUS=(1.5,0.25), NC+=(1.375,0.5), NC-=(1.375,0.375)
    prInst(cv "analogLib" "res"  "Rn_src"  1.0:1.125 "R0" '(("r" "73") ("isnoisy" "yes")))
    prInst(cv "analogLib" "gnd"  "Gn1"     1.0:0.625 "R0" nil)
    prInst(cv "analogLib" "vcvs" "E_noise" 1.5:0.625 "R0" '(("egain" "1")))
    prInst(cv "analogLib" "gnd"  "Gn2"     1.25:0.375 "R0" nil)
    prWire(cv list(1.0:0.75 1.0:0.625))
    prWire(cv list(1.0:1.125 1.375:1.125 1.375:0.5) "VNOISE" 1.1875:1.1875)
    prWire(cv list(1.375:0.375 1.25:0.375))
    prWire(cv list(1.25:0.25 1.5:0.25))
    prWire(cv list(1.5:0.625 2.125:0.625 2.125:-0.125) "INP_N" 1.8125:0.6875)

    ;; Stage 1 Dominant Pole: G1 (vccs ggain=-1m -> non-inverting V_NP1 = +2000*(INP_N - INM))
    ;; G1 at (2.25, 0.0) R0: PLUS=(2.25,0), MINUS=(2.25,-0.375), NC+=(2.125,-0.125), NC-=(2.125,-0.25)
    prInst(cv "analogLib" "vccs" "G1"  2.25:0.0   "R0" '(("ggain" "-1m")))
    prInst(cv "analogLib" "gnd"  "G1g" 2.25:-0.625 "R0" nil)
    prInst(cv "analogLib" "res"  "R1"  2.75:0.0   "R0" '(("r" "2M") ("isnoisy" "no")))
    prInst(cv "analogLib" "gnd"  "R1g" 2.75:-0.625 "R0" nil)
    prInst(cv "analogLib" "cap"  "C1"  3.25:0.0   "R0" '(("c" "15.915f")))
    prInst(cv "analogLib" "gnd"  "C1g" 3.25:-0.625 "R0" nil)
    prWire(cv list(2.25:-0.375 2.25:-0.625))
    prWire(cv list(2.75:-0.375 2.75:-0.625))
    prWire(cv list(3.25:-0.375 3.25:-0.625))
    prWire(cv list(2.25:0.0 3.75:0.0 3.75:-0.125 4.125:-0.125) "N_P1" 3.5:0.0625)

    ;; Stage 2 Non-Dominant Pole (fp2 = 12 GHz): E2(x1) -> R2(1k) -> C2(13.263f)
    prInst(cv "analogLib" "vcvs" "E2"  4.25:0.0   "R0" '(("egain" "1")))
    prInst(cv "analogLib" "gnd"  "E2g" 4.25:-0.625 "R0" nil)
    prInst(cv "analogLib" "gnd"  "E2n" 3.875:-0.625 "R0" nil)
    prInst(cv "analogLib" "res"  "R2"  4.5:0.0    "R90" '(("r" "1k") ("isnoisy" "no")))
    prInst(cv "analogLib" "cap"  "C2"  5.125:0.0  "R0" '(("c" "13.263f")))
    prInst(cv "analogLib" "gnd"  "C2g" 5.125:-0.625 "R0" nil)
    prWire(cv list(4.25:-0.375 4.25:-0.625))
    prWire(cv list(4.125:-0.25 3.875:-0.25 3.875:-0.625))
    prWire(cv list(4.25:0.0 4.5:0.0))
    prWire(cv list(4.875:0.0 5.5:0.0 5.5:-0.125 5.875:-0.125) "N_P2" 5.3125:0.0625)
    prWire(cv list(5.125:-0.375 5.125:-0.625))

    ;; Output Buffer + Rout = 3 Ohm
    prInst(cv "analogLib" "vcvs" "E3"   6.0:0.0    "R0" '(("egain" "1")))
    prInst(cv "analogLib" "gnd"  "E3g"  6.0:-0.625 "R0" nil)
    prInst(cv "analogLib" "gnd"  "E3n"  5.625:-0.625 "R0" nil)
    prInst(cv "analogLib" "res"  "Rout" 6.375:0.0  "R90" '(("r" "3") ("isnoisy" "no")))
    prWire(cv list(6.0:-0.375 6.0:-0.625))
    prWire(cv list(5.875:-0.25 5.625:-0.25 5.625:-0.625))
    prWire(cv list(6.0:0.0 6.375:0.0))
    prWire(cv list(6.75:0.0 7.25:0.0) "OUT" 7.0:0.0625)

    prCheckSave(cv "opamp_hs_macro")

    ;; 3-pin Op-Amp triangle symbol
    cv = dbOpenCellViewByType(libName "opamp_hs_macro" "symbol" "schematicSymbol" "w")
    dbCreatePolygon(cv '("device" "drawing") list(0.0:0.5 0.0:-0.5 1.25:0.0))
    dbCreateLine(cv '("pin" "drawing") list(-0.25:0.25 0.0:0.25))
    dbCreateLine(cv '("pin" "drawing") list(-0.25:-0.25 0.0:-0.25))
    dbCreateLine(cv '("pin" "drawing") list(1.25:0.0 1.5:0.0))
    foreach(ps '(("INP" "input" -0.25 0.25) ("INM" "input" -0.25 -0.25) ("OUT" "output" 1.5 0.0))
      let((nt fig px py)
        nt = dbMakeNet(cv nth(0 ps))
        dbCreateTerm(nt nth(0 ps) nth(1 ps))
        px = nth(2 ps) py = nth(3 ps)
        fig = dbCreateRect(cv '("pin" "drawing") list((px-0.025):(py-0.025) (px+0.025):(py+0.025)))
        dbCreatePin(nt fig)
      )
    )
    dbCreateLabel(cv '("pin" "label") 0.08:0.25 "+" "centerLeft" "R0" "euroStyle" 0.08)
    dbCreateLabel(cv '("pin" "label") 0.08:-0.25 "-" "centerLeft" "R0" "euroStyle" 0.08)
    dbCreateLabel(cv '("device" "label") 0.45:0.0 "10GHz" "centerCenter" "R0" "euroStyle" 0.055)
    dbCreateLabel(cv '("annotate" "drawing7") 0.5:0.5625 "cdsName()" "lowerCenter" "R0" "euroStyle" 0.0625)
    dbCreateRect(cv '("instance" "drawing") list(-0.25:-0.5 1.5:0.625))
    dbSave(cv)
    dbClose(cv)
  )

  ;; ==========================================================================
  ;; CELL 2: ind_smd_220n (Realistic SMD RF Inductor: L + noisy ESR || Cpar)
  ;;   Symbol pins: P1=(0.0, 0.0), P2=(1.0, 0.0)
  ;; ==========================================================================
  let((cv cellId cdf)
    cv = dbOpenCellViewByType(libName "ind_smd_220n" "schematic" "schematic" "w")
    prAddPin(cv "P1" "inputOutput" 0.0:0.0 "R0")
    prAddPin(cv "P2" "inputOutput" 2.0:0.0 "R0")
    prInst(cv "analogLib" "ind" "L_core" 0.375:0.0  "R90" '(("l" "pPar(\"Lval\")")))
    prInst(cv "analogLib" "res" "R_esr"  1.125:0.0  "R90" '(("r" "pPar(\"ESR\")") ("isnoisy" "yes")))
    prInst(cv "analogLib" "cap" "C_par"  0.75:0.5   "R90" '(("c" "pPar(\"Cpar\")")))
    prWire(cv list(0.0:0.0 0.375:0.0) "P1" 0.1875:0.0625)
    prWire(cv list(0.75:0.0 1.125:0.0))
    prWire(cv list(1.5:0.0 2.0:0.0) "P2" 1.75:0.0625)
    prWire(cv list(0.25:0.0 0.25:0.5 0.75:0.5))
    prWire(cv list(1.125:0.5 1.75:0.5 1.75:0.0))
    prCheckSave(cv "ind_smd_220n")

    ;; Clean compact 2-pin symbol: P1=(0.0, 0.0), P2=(1.0, 0.0)
    cv = dbOpenCellViewByType(libName "ind_smd_220n" "symbol" "schematicSymbol" "w")
    dbCreateRect(cv '("device" "drawing") list(0.125:-0.15 0.875:0.15))
    dbCreateLine(cv '("pin" "drawing") list(0.0:0.0 0.125:0.0))
    dbCreateLine(cv '("pin" "drawing") list(0.875:0.0 1.0:0.0))
    foreach(ps '(("P1" 0.0) ("P2" 1.0))
      let((nt fig px)
        nt = dbMakeNet(cv car(ps))
        dbCreateTerm(nt car(ps) "inputOutput")
        px = cadr(ps)
        fig = dbCreateRect(cv '("pin" "drawing") list((px-0.025):-0.025 (px+0.025):0.025))
        dbCreatePin(nt fig)
      )
    )
    dbCreateLabel(cv '("device" "label") 0.5:0.0 "L_Q60" "centerCenter" "R0" "euroStyle" 0.05)
    dbCreateLabel(cv '("annotate" "drawing7") 0.5:0.2 "cdsName()" "lowerCenter" "R0" "euroStyle" 0.055)
    dbCreateRect(cv '("instance" "drawing") list(0.0:-0.1875 1.0:0.25))
    dbSave(cv)
    dbClose(cv)

    cellId = ddGetObj(libName "ind_smd_220n")
    cdf = cdfGetBaseCellCDF(cellId)
    unless(cdf cdf = cdfCreateBaseCellCDF(cellId))
    foreach(pSpec '(("Lval" "220n") ("ESR" "3.456") ("Cpar" "0.05p"))
      unless(cdfFindParamByName(cdf car(pSpec))
        cdfCreateParam(cdf
          ?name car(pSpec) ?prompt car(pSpec) ?type "string"
          ?defValue cadr(pSpec) ?parseAsNumber "yes" ?parseAsCEL "yes")
      )
    )
    cdfSaveCDF(cdf)
  )

  ;; ==========================================================================
  ;; CELL 3: ngd_biquad_par_real (Dual Parallel-RLC Active Inverting Biquad)
  ;;   Input branch (IN - VG):  Rz || ind_smd_220n || Cz
  ;;   Feedback     (VG - OUT): Rp || ind_smd_220n || Cp
  ;;   Active core: opamp_hs_macro (INP=GND, INM=VG, OUT=OUT)
  ;; ==========================================================================
  let((cv cellId cdf)
    cv = dbOpenCellViewByType(libName "ngd_biquad_par_real" "schematic" "schematic" "w")
    prAddPin(cv "IN"  "input"  0.0:0.0 "R0")
    prAddPin(cv "OUT" "output" 5.5:0.0 "R0")

    ;; Input Parallel-RLC branch between x=0.5 (IN) and x=2.0 (VG)
    prInst(cv "analogLib" "res" "Rz" 1.0:0.5   "R90" '(("r" "pPar(\"Rz\")") ("isnoisy" "yes")))
    prInst(cv libName "ind_smd_220n" "Lz" 0.75:0.0 "R0" '(("Lval" "pPar(\"Lval\")") ("ESR" "pPar(\"ESR\")") ("Cpar" "pPar(\"Cpar\")")))
    prInst(cv "analogLib" "cap" "Cz" 1.0:-0.5  "R90" '(("c" "pPar(\"Cz\")")))

    prWire(cv list(0.0:0.0 0.75:0.0) "IN" 0.1875:0.0625)
    prWire(cv list(0.5:0.0 0.5:0.5 1.0:0.5))
    prWire(cv list(0.375:0.0 0.375:-0.5 1.0:-0.5))
    prWire(cv list(1.375:0.5  2.0:0.5  2.0:0.0))
    prWire(cv list(1.75:0.0   2.5:0.0) "VG" 2.25:0.0625)
    prWire(cv list(1.375:-0.5 2.125:-0.5 2.125:0.0))

    ;; Feedback Parallel-RLC branch between x=2.5 (VG) and x=4.75 (OUT) above op-amp (y=1.25..2.25)
    prInst(cv "analogLib" "res" "Rp" 3.375:2.0  "R90" '(("r" "pPar(\"Rp\")") ("isnoisy" "yes")))
    prInst(cv libName "ind_smd_220n" "Lp" 3.125:1.5 "R0" '(("Lval" "pPar(\"Lval\")") ("ESR" "pPar(\"ESR\")") ("Cpar" "pPar(\"Cpar\")")))
    prInst(cv "analogLib" "cap" "Cp" 3.375:1.0  "R90" '(("c" "pPar(\"Cp\")")))

    prWire(cv list(2.5:0.0 2.5:1.5 3.125:1.5))
    prWire(cv list(2.5:1.5 2.5:2.0 3.375:2.0))
    prWire(cv list(2.5:1.0 3.375:1.0))
    prWire(cv list(3.75:2.0  4.75:2.0 4.75:1.5))
    prWire(cv list(4.125:1.5 4.75:1.5 4.75:0.0))
    prWire(cv list(3.75:1.0  4.75:1.0))

    ;; Op-Amp Uamp at (3.25, 0.0) R0: INP=(3.0, 0.25), INM=(3.0, -0.25), OUT=(4.75, 0.0)
    prInst(cv libName "opamp_hs_macro" "Uamp" 3.25:0.0 "R0" nil)
    prInst(cv "analogLib" "gnd" "Gamp" 2.75:0.25 "R0" nil)
    prWire(cv list(2.75:0.25 3.0:0.25))
    prWire(cv list(2.5:0.0 2.5:-0.25 3.0:-0.25))
    prWire(cv list(4.75:0.0 5.5:0.0) "OUT" 5.125:0.0625)

    prCheckSave(cv "ngd_biquad_par_real")
    prMake2PinSymbol(libName "ngd_biquad_par_real" "NGD Par-Real")

    cellId = ddGetObj(libName "ngd_biquad_par_real")
    cdf = cdfGetBaseCellCDF(cellId)
    unless(cdf cdf = cdfCreateBaseCellCDF(cellId))
    foreach(pSpec '(("Rz" "1k") ("Cz" "4p") ("Rp" "1k") ("Cp" "3p") ("Lval" "220n") ("ESR" "3.456") ("Cpar" "0.05p"))
      unless(cdfFindParamByName(cdf car(pSpec))
        cdfCreateParam(cdf
          ?name car(pSpec) ?prompt car(pSpec) ?type "string"
          ?defValue cadr(pSpec) ?parseAsNumber "yes" ?parseAsCEL "yes")
      )
    )
    cdfSaveCDF(cdf)
  )

  ;; Helper: place a realistic non-inverting unity buffer (Uamp at x,y -> INP=(x-0.25,y+0.25), OUT=(x+1.5,y))
  procedure(prUnityBuf(cv name x y)
    prInst(cv libName "opamp_hs_macro" name x:y "R0" nil)
    prWire(cv list((x+1.5):y (x+1.5):(y-0.625) (x-0.25):(y-0.625) (x-0.25):(y-0.25)))
  )

  ;; Helper: place a realistic non-inverting x2 buffer (Rf=500, Rg=500)
  procedure(prGain2Buf(cv name x y)
    prInst(cv libName "opamp_hs_macro" name x:y "R0" nil)
    prInst(cv "analogLib" "res" strcat(name "_Rf") (x+0.375):(y-0.75) "R90" '(("r" "500") ("isnoisy" "yes")))
    prInst(cv "analogLib" "res" strcat(name "_Rg") (x-0.25):(y-0.75)  "R0"  '(("r" "500") ("isnoisy" "yes")))
    prInst(cv "analogLib" "gnd" strcat(name "_Gg") (x-0.25):(y-1.25)  "R0"  nil)
    prWire(cv list((x-0.25):(y-0.25) (x-0.25):(y-0.75) (x+0.375):(y-0.75)))
    prWire(cv list((x+0.75):(y-0.75) (x+1.5):(y-0.75) (x+1.5):y))
    prWire(cv list((x-0.25):(y-1.125) (x-0.25):(y-1.25)))
  )

  ;; ==========================================================================
  ;; CELL 4: ext_bpf_bessel4_real (Realistic Bessel4 w/ opamp_hs_macro + QL=60)
  ;;   B1: R_ext=190.506, L1=100.512n (ESR=1.579), C1=10p
  ;;   B2: R_ext=109.759, L2=79.971n  (ESR=1.256), C2=10p
  ;; ==========================================================================
  let((cv)
    cv = dbOpenCellViewByType(libName "ext_bpf_bessel4_real" "schematic" "schematic" "w")
    prAddPin(cv "IN" "input" 0.0:0.25 "R0")
    prInst(cv "analogLib" "res" "Rin50" 0.375:0.25 "R0" '(("r" "50") ("isnoisy" "yes")))
    prInst(cv "analogLib" "gnd" "Gin"   0.375:-0.25 "R0" nil)
    prWire(cv list(0.0:0.25 0.75:0.25) "IN" 0.1875:0.3125)
    prWire(cv list(0.375:-0.125 0.375:-0.25))

    ;; Uin unity buffer at (1.0, 0.0): INP=(0.75, 0.25), OUT=(2.5, 0.0)
    prUnityBuf(cv "Uin" 1.0 0.0)

    ;; Stage B1
    prInst(cv "analogLib" "res" "R1" 2.75:0.0 "R90" '(("r" "190.506") ("isnoisy" "yes")))
    prInst(cv libName "ind_smd_220n" "L1" 3.375:0.0 "R0" '(("Lval" "100.512n") ("ESR" "1.579") ("Cpar" "0.05p")))
    prInst(cv "analogLib" "cap" "C1" 4.625:0.0 "R0" '(("c" "10p")))
    prInst(cv "analogLib" "gnd" "G1" 4.625:-0.5 "R0" nil)
    prWire(cv list(2.5:0.0 2.75:0.0))
    prWire(cv list(3.125:0.0 3.375:0.0))
    prWire(cv list(4.375:0.0 4.875:0.0 4.875:0.25 5.0:0.25))
    prWire(cv list(4.625:-0.375 4.625:-0.5))

    ;; U1 unity buffer at (5.25, 0.0): INP=(5.0, 0.25), OUT=(6.75, 0.0)
    prUnityBuf(cv "U1" 5.25 0.0)

    ;; Stage B2
    prInst(cv "analogLib" "res" "R2" 7.0:0.0 "R90" '(("r" "109.759") ("isnoisy" "yes")))
    prInst(cv libName "ind_smd_220n" "L2" 7.625:0.0 "R0" '(("Lval" "79.971n") ("ESR" "1.256") ("Cpar" "0.05p")))
    prInst(cv "analogLib" "cap" "C2" 8.875:0.0 "R0" '(("c" "10p")))
    prInst(cv "analogLib" "gnd" "G2" 8.875:-0.5 "R0" nil)
    prWire(cv list(6.75:0.0 7.0:0.0))
    prWire(cv list(7.375:0.0 7.625:0.0))
    prWire(cv list(8.625:0.0 9.125:0.0 9.125:0.25 9.25:0.25))
    prWire(cv list(8.875:-0.375 8.875:-0.5))

    ;; Uout x2 buffer at (9.5, 0.0): INP=(9.25, 0.25), OUT=(11.0, 0.0) + Rout50
    prGain2Buf(cv "Uout" 9.5 0.0)
    prInst(cv "analogLib" "res" "Rout50" 11.25:0.0 "R90" '(("r" "50") ("isnoisy" "yes")))
    prAddPin(cv "OUT" "output" 12.0:0.0 "R0")
    prWire(cv list(11.0:0.0 11.25:0.0))
    prWire(cv list(11.625:0.0 12.0:0.0) "OUT" 11.8125:0.0625)

    prCheckSave(cv "ext_bpf_bessel4_real")
    prMake2PinSymbol(libName "ext_bpf_bessel4_real" "Bessel4 Real")
  )

  ;; Helper: build cascaded real Dual Parallel-RLC NGD top-level cell
  procedure(prBuildRealCascade(cellName titleStr stageList)
    let((cv mBiquad x idx inst xEnd)
      cv = dbOpenCellViewByType(libName cellName "schematic" "schematic" "w")
      mBiquad = dbOpenCellViewByType(libName "ngd_biquad_par_real" "symbol" nil "r")

      prAddPin(cv "IN" "input" 0.0:0.25 "R0")
      prInst(cv "analogLib" "res" "Rin50" 0.375:0.25 "R0" '(("r" "50") ("isnoisy" "yes")))
      prInst(cv "analogLib" "gnd" "Gin"   0.375:-0.25 "R0" nil)
      prWire(cv list(0.0:0.25 0.75:0.25) "IN" 0.1875:0.3125)
      prWire(cv list(0.375:-0.125 0.375:-0.25))

      ;; Uin unity buffer at (1.0, 0.0): INP=(0.75, 0.25), OUT=(2.5, 0.0)
      prUnityBuf(cv "Uin" 1.0 0.0)
      prWire(cv list(2.5:0.0 2.75:0.0) "N0" 2.625:0.0625)

      ;; Place stages cleanly: Biquad IN=(x-0.25, 0), OUT=(x+1.75, 0)
      x = 3.0
      idx = 1
      foreach(st stageList
        inst = dbCreateInst(cv mBiquad sprintf(nil "S%d" idx) x:0.0 "R0" 1)
        dbReplaceProp(inst "Rz"   "string" nth(0 st))
        dbReplaceProp(inst "Cz"   "string" nth(1 st))
        dbReplaceProp(inst "Rp"   "string" nth(2 st))
        dbReplaceProp(inst "Cp"   "string" nth(3 st))
        dbReplaceProp(inst "Lval" "string" "220n")
        dbReplaceProp(inst "ESR"  "string" "3.456")
        dbReplaceProp(inst "Cpar" "string" "0.05p")
        when(idx > 1
          prWire(cv list((x - 0.75):0.0 (x - 0.25):0.0) sprintf(nil "N%d" idx-1) (x - 0.5):0.0625)
        )
        x = x + 2.5
        idx = idx + 1
      )
      xEnd = x - 0.75  ;; OUT pin of last stage

      ;; Uout x2 buffer at (xEnd + 0.75, 0.0): INP=(xEnd+0.5, 0.25), OUT=(xEnd+2.25, 0.0)
      prWire(cv list(xEnd:0.0 (xEnd + 0.375):0.0 (xEnd + 0.375):0.25 (xEnd + 0.5):0.25))
      prGain2Buf(cv "Uout" (xEnd + 0.75) 0.0)
      prInst(cv "analogLib" "res" "Rout50" (xEnd + 2.5):0.0 "R90" '(("r" "50") ("isnoisy" "yes")))
      prAddPin(cv "OUT" "output" (xEnd + 3.25):0.0 "R0")
      prWire(cv list((xEnd + 2.25):0.0 (xEnd + 2.5):0.0))
      prWire(cv list((xEnd + 2.875):0.0 (xEnd + 3.25):0.0) "OUT" (xEnd + 3.0625):0.0625)

      dbClose(mBiquad)
      prCheckSave(cv cellName)
      prMake2PinSymbol(libName cellName titleStr)
    )
  )

  ;; ==========================================================================
  ;; CELL 5: ngd_cons_coeq12_real (Pre-distorted & Stage-Ordered 6-Stage Cons12)
  ;;   All inductors = 220 nH (QL=60), minPM=65.5 deg, NGD=2.734ns (+-9.02%)
  ;; ==========================================================================
  prBuildRealCascade("ngd_cons_coeq12_real" "Cons12 Real"
    '(("611.04"  "2.0831p"  "374.21"  "0.7610p")
      ("5396.57" "4.1444p"  "647.98"  "1.7344p")
      ("76.86"   "10.5566p" "1223.11" "3.8780p")
      ("677.35"  "4.1858p"  "1241.87" "3.0630p")
      ("3597.82" "3.9613p"  "814.88"  "2.6289p")
      ("241.56"  "5.6736p"  "1585.46" "3.5581p"))
  )

  ;; ==========================================================================
  ;; CELL 6: ngd_aggr_pure16_real (Pre-distorted & Stage-Ordered 8-Stage Aggr16)
  ;;   All inductors = 220 nH (QL=60), minPM=58.6 deg, PB=3.01dB, NGD=3.516ns
  ;; ==========================================================================
  prBuildRealCascade("ngd_aggr_pure16_real" "Aggr16 Real"
    '(("10275.95"  "4.3278p"  "13475.13" "4.5518p")
      ("79561.65"  "4.0956p"  "29806.80" "3.7209p")
      ("199998.90" "4.1852p"  "38791.57" "3.5453p")
      ("279.52"    "6.4596p"  "906.12"   "1.6481p")
      ("100383.35" "4.0228p"  "1741.76"  "3.2143p")
      ("3523.52"   "4.1704p"  "3278.23"  "3.2044p")
      ("657.85"    "3.5712p"  "701.90"   "0.7330p")
      ("61.80"     "20.3340p" "654.64"   "3.4024p"))
  )

  ;; ==========================================================================
  ;; CELLS 7-9: 50-Ohm 2-Port SP + Noise Testbenches
  ;; ==========================================================================
  procedure(prBuild2PortTB(tbName dutCell @optional (preCell nil))
    let((cv mDut mPre xDut xOut)
      cv = dbOpenCellViewByType(libName tbName "schematic" "schematic" "w")
      prInst(cv "analogLib" "port" "PORT1" 0.0:0.0 "R0" '(("num" "1") ("r" "50") ("srcType" "sine")))
      prInst(cv "analogLib" "gnd"  "GP1"   0.0:-0.75 "R0" nil)
      prWire(cv list(0.0:-0.5 0.0:-0.75))

      if(preCell then
        mPre = dbOpenCellViewByType(libName preCell "symbol" nil "r")
        dbCreateInst(cv mPre "I_EXT" 1.0:0.0 "R0" 1)
        dbClose(mPre)
        prWire(cv list(0.0:0.0 0.75:0.0) "VIN" 0.375:0.0625)
        prWire(cv list(2.75:0.0 3.25:0.0) "VMID" 3.0:0.0625)
        xDut = 3.5
      else
        prWire(cv list(0.0:0.0 0.75:0.0) "VIN" 0.375:0.0625)
        xDut = 1.0
      )

      mDut = dbOpenCellViewByType(libName dutCell "symbol" nil "r")
      dbCreateInst(cv mDut "I_DUT" xDut:0.0 "R0" 1)
      dbClose(mDut)
      xOut = xDut + 1.75

      prInst(cv "analogLib" "port" "PORT2" (xOut + 0.75):0.0 "R0" '(("num" "2") ("r" "50") ("srcType" "dc")))
      prInst(cv "analogLib" "gnd"  "GP2"   (xOut + 0.75):-0.75 "R0" nil)
      prWire(cv list(xOut:0.0 (xOut + 0.75):0.0) "VOUT" (xOut + 0.375):0.0625)
      prWire(cv list((xOut + 0.75):-0.5 (xOut + 0.75):-0.75))

      prCheckSave(cv tbName)
    )
  )

  prBuild2PortTB("tb_ngd_cons_real"         "ngd_cons_coeq12_real")
  prBuild2PortTB("tb_ngd_cons_cascade_real" "ngd_cons_coeq12_real" "ext_bpf_bessel4_real")
  prBuild2PortTB("tb_ngd_aggr_real"         "ngd_aggr_pure16_real")

  ;; ==========================================================================
  ;; CELLS 10-11: Native Spectre STB Loop-Stability Testbenches (w/ iprobe!)
  ;;   Breaks feedback loop right at op-amp OUT -> feedback branch via IPRB0
  ;; ==========================================================================
  procedure(prBuildStbTB(tbName Rz Cz Rp Cp)
    let((cv)
      cv = dbOpenCellViewByType(libName tbName "schematic" "schematic" "w")
      ;; Grounded AC input (0-ohm source impedance from previous op-amp stage)
      prInst(cv "analogLib" "gnd" "Gin" 0.0:0.0 "R0" nil)

      ;; Input Parallel-RLC branch (0.5 -> 2.0)
      prInst(cv "analogLib" "res" "Rz" 1.0:0.5   "R90" list(list("r" Rz) '("isnoisy" "yes")))
      prInst(cv libName "ind_smd_220n" "Lz" 0.75:0.0 "R0" '(("Lval" "220n") ("ESR" "3.456") ("Cpar" "0.05p")))
      prInst(cv "analogLib" "cap" "Cz" 1.0:-0.5  "R90" list(list("c" Cz)))
      prWire(cv list(0.0:0.0 0.75:0.0))
      prWire(cv list(0.5:0.0 0.5:0.5 1.0:0.5))
      prWire(cv list(0.375:0.0 0.375:-0.5 1.0:-0.5))
      prWire(cv list(1.375:0.5 2.0:0.5 2.0:0.0))
      prWire(cv list(1.75:0.0  2.5:0.0) "VG" 2.25:0.0625)
      prWire(cv list(1.375:-0.5 2.125:-0.5 2.125:0.0))

      ;; Feedback Parallel-RLC branch (2.5 -> 4.75)
      prInst(cv "analogLib" "res" "Rp" 3.375:2.0  "R90" list(list("r" Rp) '("isnoisy" "yes")))
      prInst(cv libName "ind_smd_220n" "Lp" 3.125:1.5 "R0" '(("Lval" "220n") ("ESR" "3.456") ("Cpar" "0.05p")))
      prInst(cv "analogLib" "cap" "Cp" 3.375:1.0  "R90" list(list("c" Cp)))
      prWire(cv list(2.5:0.0 2.5:1.5 3.125:1.5))
      prWire(cv list(2.5:1.5 2.5:2.0 3.375:2.0))
      prWire(cv list(2.5:1.0 3.375:1.0))
      prWire(cv list(3.75:2.0  4.75:2.0 4.75:1.5))
      prWire(cv list(4.125:1.5 4.75:1.5 4.75:0.5))
      prWire(cv list(3.75:1.0  4.75:1.0))

      ;; iprobe IPRB0 at (5.0, 0.8125) R0: PLUS=(4.9375, 0.5), MINUS=(5.0625, 0.5)
      prInst(cv "analogLib" "iprobe" "IPRB0" 5.0:0.8125 "R0" nil)
      prWire(cv list(4.75:0.5 4.9375:0.5))
      prWire(cv list(5.0625:0.5 5.25:0.5 5.25:0.0 4.75:0.0) "VOUT" 5.3125:0.25)

      ;; Op-amp Uamp at (3.25, 0.0): INP=(3.0, 0.25), INM=(3.0, -0.25), OUT=(4.75, 0.0)
      prInst(cv libName "opamp_hs_macro" "Uamp" 3.25:0.0 "R0" nil)
      prInst(cv "analogLib" "gnd" "Gamp" 2.75:0.25 "R0" nil)
      prWire(cv list(2.75:0.25 3.0:0.25))
      prWire(cv list(2.5:0.0 2.5:-0.25 3.0:-0.25))

      prCheckSave(cv tbName)
    )
  )

  ;; Worst-case PM stages: Cons12 S4 (PM=65.5 deg), Aggr16 S1 (PM=58.6 deg)
  prBuildStbTB("tb_stb_cons_real" "677.35"   "4.1858p" "1241.87"  "3.0630p")
  prBuildStbTB("tb_stb_aggr_real" "10275.95" "4.3278p" "13475.13" "4.5518p")

  paRealBuildLog = strcat(paRealBuildLog "\n[PA_NGD] ALL 11 REALISTIC HARDWARE CELLS BUILT!\n")
)
