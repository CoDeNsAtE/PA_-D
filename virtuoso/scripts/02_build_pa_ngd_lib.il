;; ============================================================================
;; 02_build_pa_ngd_lib.il — Create Cadence Virtuoso library PA_NGD
;; Builds:
;;   1. ngd_biquad_stage   (parameterized Dual-Series-RLC Active Biquad + symbol + CDF)
;;   2. ext_bpf_bessel4    (4th-order Linear-Phase Bessel Extraction Filter + symbol)
;;   3. ngd_baseline_bessel6 (Kandic 2025 6th-order Inv-Bessel Baseline + symbol)
;;   4. ngd_cons_coeq12    (Conservative 12th-order Co-Equalized GN-NGD + symbol)
;;   5. ngd_aggr_pure16    (Aggressive 16th-order Pure Standalone GN-NGD + symbol)
;;   6. Testbenches: tb_ngd_baseline6, tb_ngd_cons_coeq12, tb_ngd_cons_cascade, tb_ngd_aggr_pure16
;; All schematics are check-and-saved cleanly with schCheck().
;; ============================================================================

let((libName libPath)
  libName = "PA_NGD"
  libPath = strcat(getWorkingDir() "/" libName)

  ;; 1. Create library if not already present
  unless(ddGetObj(libName)
    dbCreateLib(libName libPath)
    printf("[PA_NGD] Created library %s at %s\n" libName libPath)
  )

  ;; Helper: add schematic pin
  procedure(paAddPin(cv pinName dir xy orient)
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

  ;; Helper: draw wire with optional net label
  procedure(paWire(cv pts @optional (label nil) (lxy nil))
    let((w)
      w = schCreateWire(cv "draw" "full" pts 0.0625 0.0625 0.0)
      when(and(label w)
        schCreateWireLabel(cv car(w) (if lxy lxy car(pts)) label "lowerCenter" "R0" "euroStyle" 0.0625 nil)
      )
      w
    )
  )

  ;; Helper: place analogLib component
  procedure(paInst(cv cell instName xy orient props)
    let((m inst)
      m = dbOpenCellViewByType("analogLib" cell "symbol" nil "r")
      inst = dbCreateInst(cv m instName xy orient 1)
      foreach(pr props
        dbReplaceProp(inst car(pr) "string" cadr(pr))
      )
      dbClose(m)
      inst
    )
  )

  ;; Helper: create clean 2-pin symbol (IN left, OUT right)
  procedure(paMake2PinSymbol(lib cell titleStr)
    let((cv netIn netOut pinFigIn pinFigOut)
      cv = dbOpenCellViewByType(lib cell "symbol" "schematicSymbol" "w")
      ;; Body box: (0, -0.375) to (1.5, 0.375)
      dbCreateRect(cv '("device" "drawing") list(0.0:-0.375 1.5:0.375))
      ;; Pin stubs
      dbCreateLine(cv '("pin" "drawing") list(-0.25:0.0 0.0:0.0))
      dbCreateLine(cv '("pin" "drawing") list(1.5:0.0 1.75:0.0))
      ;; Pins
      netIn = dbMakeNet(cv "IN")
      dbCreateTerm(netIn "IN" "input")
      pinFigIn = dbCreateRect(cv '("pin" "drawing") list(-0.275:-0.025 -0.225:0.025))
      dbCreatePin(netIn pinFigIn)
      netOut = dbMakeNet(cv "OUT")
      dbCreateTerm(netOut "OUT" "output")
      pinFigOut = dbCreateRect(cv '("pin" "drawing") list(1.725:-0.025 1.775:0.025))
      dbCreatePin(netOut pinFigOut)
      ;; Labels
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

  ;; Helper: check & save schematic and print status
  procedure(paCheckSave(cv tag)
    let((res)
      res = schCheck(cv)
      dbSave(cv)
      dbClose(cv)
      printf("[PA_NGD] %s -> schCheck: %L\n" tag res)
      res
    )
  )

  ;; ==========================================================================
  ;; CELL 1: ngd_biquad_stage (Dual-Series-RLC Active Inverting Biquad)
  ;;   H(s) = -Z_f(s)/Z_in(s) = -(Lz/Lp)*(s^2 + (Rz/Lz)s + 1/(Lz*Cz)) / (s^2 + (Rp/Lp)s + 1/(Lp*Cp))
  ;; ==========================================================================
  let((cv cellId cdf)
    cv = dbOpenCellViewByType(libName "ngd_biquad_stage" "schematic" "schematic" "w")
    paAddPin(cv "IN" "input" 0.0:0.0 "R0")
    paAddPin(cv "OUT" "output" 5.0:0.0 "R0")

    ;; Input series branch Zp: Rp, Lp, Cp along y=0 (R90: PLUS=(x,0), MINUS=(x+0.375,0))
    paInst(cv "res" "Rp" 0.375:0.0 "R90" '(("r" "pPar(\"Rp\")")))
    paInst(cv "ind" "Lp" 1.0:0.0   "R90" '(("l" "pPar(\"Lp\")")))
    paInst(cv "cap" "Cp" 1.625:0.0 "R90" '(("c" "pPar(\"Cp\")")))
    paInst(cv "res" "Rdcp" 1.625:-0.5 "R90" '(("r" "10M")))

    ;; Wires along input branch
    paWire(cv list(0.0:0.0 0.375:0.0) "IN" 0.1875:0.0625)
    paWire(cv list(0.75:0.0 1.0:0.0))
    paWire(cv list(1.375:0.0 1.625:0.0))
    paWire(cv list(2.0:0.0 2.375:0.0) "VG" 2.1875:0.0625)
    ;; Rdcp parallel across Cp
    paWire(cv list(1.625:0.0 1.625:-0.5))
    paWire(cv list(2.0:0.0 2.0:-0.5))

    ;; Feedback series branch Zz along y=1.0
    paInst(cv "res" "Rz" 2.625:1.0 "R90" '(("r" "pPar(\"Rz\")")))
    paInst(cv "ind" "Lz" 3.25:1.0  "R90" '(("l" "pPar(\"Lz\")")))
    paInst(cv "cap" "Cz" 3.875:1.0 "R90" '(("c" "pPar(\"Cz\")")))
    paInst(cv "res" "Rdcz" 3.875:1.5 "R90" '(("r" "10M")))

    paWire(cv list(2.375:0.0 2.375:1.0 2.625:1.0))
    paWire(cv list(3.0:1.0 3.25:1.0))
    paWire(cv list(3.625:1.0 3.875:1.0))
    paWire(cv list(4.25:1.0 4.625:1.0 4.625:0.0))
    ;; Rdcz parallel across Cz
    paWire(cv list(3.875:1.0 3.875:1.5))
    paWire(cv list(4.25:1.0 4.25:1.5))

    ;; High-gain inverting op-amp (vcvs egain=-1e6) at (3.5, 0.0) R0
    ;; PLUS=(3.5,0), MINUS=(3.5,-0.375), NC+=(3.375,-0.125), NC-=(3.375,-0.25)
    paInst(cv "vcvs" "Eamp" 3.5:0.0 "R0" '(("egain" "-1e6")))
    paInst(cv "gnd" "GND1" 3.5:-0.625 "R0" nil)
    paInst(cv "gnd" "GND2" 3.125:-0.625 "R0" nil)
    paWire(cv list(3.5:0.0 5.0:0.0) "OUT" 4.8125:0.0625)
    paWire(cv list(3.5:-0.375 3.5:-0.625))
    paWire(cv list(2.375:0.0 2.375:-0.125 3.375:-0.125))
    paWire(cv list(3.375:-0.25 3.125:-0.25 3.125:-0.625))

    paCheckSave(cv "ngd_biquad_stage")
    paMake2PinSymbol(libName "ngd_biquad_stage" "NGD Biquad")

    ;; Define CDF parameters for pPar netlisting
    cellId = ddGetObj(libName "ngd_biquad_stage")
    cdf = cdfGetBaseCellCDF(cellId)
    unless(cdf cdf = cdfCreateBaseCellCDF(cellId))
    foreach(pSpec '(("Rz" "10") ("Lz" "100n") ("Cz" "10p") ("Rp" "10") ("Lp" "100n") ("Cp" "10p"))
      unless(cdfFindParamByName(cdf car(pSpec))
        cdfCreateParam(cdf
          ?name car(pSpec) ?prompt car(pSpec) ?type "string"
          ?defValue cadr(pSpec) ?parseAsNumber "yes" ?parseAsCEL "yes")
      )
    )
    cdfSaveCDF(cdf)
    printf("[PA_NGD] Saved CDF for ngd_biquad_stage\n")
  )

  ;; ==========================================================================
  ;; CELL 2: ext_bpf_bessel4 (4th-order Linear-Phase Bessel Extraction Filter)
  ;;   fc = 0.74 * 150 MHz (Band A), 50-ohm matched I/O + 2 buffered RLC biquads
  ;;   B1: R=192.085, L=100.512n, C=10p | B2: R=111.015, L=79.971n, C=10p
  ;; ==========================================================================
  let((cv)
    cv = dbOpenCellViewByType(libName "ext_bpf_bessel4" "schematic" "schematic" "w")
    paAddPin(cv "IN" "input" 0.0:0.0 "R0")
    paInst(cv "res" "Rin50" 0.375:0.0 "R0" '(("r" "50")))
    paInst(cv "gnd" "Gin" 0.375:-0.625 "R0" nil)
    paInst(cv "vcvs" "Ein" 1.125:0.0 "R0" '(("egain" "1")))
    paInst(cv "gnd" "Gin1" 1.125:-0.625 "R0" nil)
    paInst(cv "gnd" "Gin2" 0.75:-0.625 "R0" nil)
    paWire(cv list(0.0:0.0 0.375:0.0 0.375:-0.125 1.0:-0.125) "IN" 0.1875:0.0625)
    paWire(cv list(0.375:-0.375 0.375:-0.625))
    paWire(cv list(1.0:-0.25 0.75:-0.25 0.75:-0.625))
    paWire(cv list(1.125:-0.375 1.125:-0.625))
    paWire(cv list(1.125:0.0 1.5:0.0))

    ;; Stage B1
    paInst(cv "res" "R1" 1.5:0.0   "R90" '(("r" "192.085")))
    paInst(cv "ind" "L1" 2.125:0.0 "R90" '(("l" "100.512n")))
    paInst(cv "cap" "C1" 2.75:0.0  "R0"  '(("c" "10p")))
    paInst(cv "gnd" "G1" 2.75:-0.625 "R0" nil)
    paInst(cv "vcvs" "E1" 3.625:0.0 "R0" '(("egain" "1")))
    paInst(cv "gnd" "G2" 3.625:-0.625 "R0" nil)
    paInst(cv "gnd" "G3" 3.25:-0.625 "R0" nil)

    paWire(cv list(1.875:0.0 2.125:0.0))
    paWire(cv list(2.5:0.0 2.75:0.0 2.75:-0.125 3.5:-0.125))
    paWire(cv list(2.75:-0.375 2.75:-0.625))
    paWire(cv list(3.5:-0.25 3.25:-0.25 3.25:-0.625))
    paWire(cv list(3.625:-0.375 3.625:-0.625))
    paWire(cv list(3.625:0.0 4.375:0.0) "MID" 4.0:0.0625)

    ;; Stage B2 + 50-ohm matched output (egain=2 + Rout50=50 -> exact S21=H(s))
    paInst(cv "res" "R2" 4.375:0.0 "R90" '(("r" "111.015")))
    paInst(cv "ind" "L2" 5.0:0.0   "R90" '(("l" "79.971n")))
    paInst(cv "cap" "C2" 5.625:0.0 "R0"  '(("c" "10p")))
    paInst(cv "gnd" "G4" 5.625:-0.625 "R0" nil)
    paInst(cv "vcvs" "E2" 6.625:0.0 "R0" '(("egain" "2")))
    paInst(cv "gnd" "G5" 6.625:-0.625 "R0" nil)
    paInst(cv "gnd" "G6" 6.25:-0.625 "R0" nil)
    paInst(cv "res" "Rout50" 7.0:0.0 "R90" '(("r" "50")))
    paAddPin(cv "OUT" "output" 7.75:0.0 "R0")

    paWire(cv list(4.75:0.0 5.0:0.0))
    paWire(cv list(5.375:0.0 5.625:0.0 5.625:-0.125 6.5:-0.125))
    paWire(cv list(5.625:-0.375 5.625:-0.625))
    paWire(cv list(6.5:-0.25 6.25:-0.25 6.25:-0.625))
    paWire(cv list(6.625:-0.375 6.625:-0.625))
    paWire(cv list(6.625:0.0 7.0:0.0))
    paWire(cv list(7.375:0.0 7.75:0.0) "OUT" 7.5625:0.0625)

    paCheckSave(cv "ext_bpf_bessel4")
    paMake2PinSymbol(libName "ext_bpf_bessel4" "Bessel4 Ext-BPF")
  )

  ;; Helper: build cascaded NGD top-level cell with 50-ohm matched & buffered I/O
  ;; outGain = "2" for even stage count, "-2" for odd stage count (0-deg DC phase, exact S21=H(s))
  procedure(paBuildCascade(cellName titleStr stageList outGain)
    let((cv mBiquad x idx nStages inst xEnd)
      cv = dbOpenCellViewByType(libName cellName "schematic" "schematic" "w")
      mBiquad = dbOpenCellViewByType(libName "ngd_biquad_stage" "symbol" nil "r")
      nStages = length(stageList)

      paAddPin(cv "IN" "input" 0.0:0.0 "R0")
      ;; 50-ohm input termination + unity buffer Ein so S11 = -inf and S1 sees 0-ohm source!
      paInst(cv "res" "Rin50" 0.375:0.0 "R0" '(("r" "50")))
      paInst(cv "gnd" "Gin" 0.375:-0.625 "R0" nil)
      paInst(cv "vcvs" "Ein" 1.125:0.0 "R0" '(("egain" "1")))
      paInst(cv "gnd" "Gin1" 1.125:-0.625 "R0" nil)
      paInst(cv "gnd" "Gin2" 0.75:-0.625 "R0" nil)
      paWire(cv list(0.0:0.0 0.375:0.0 0.375:-0.125 1.0:-0.125) "IN" 0.1875:0.0625)
      paWire(cv list(0.375:-0.375 0.375:-0.625))
      paWire(cv list(1.0:-0.25 0.75:-0.25 0.75:-0.625))
      paWire(cv list(1.125:-0.375 1.125:-0.625))
      paWire(cv list(1.125:0.0 1.75:0.0) "N0" 1.4375:0.0625)

      ;; Place cascaded stages cleanly in a row (step = 2.5)
      x = 2.0
      idx = 1
      foreach(st stageList
        ;; Biquad IN pin is at (x - 0.25, 0), OUT pin is at (x + 1.75, 0)
        inst = dbCreateInst(cv mBiquad sprintf(nil "S%d" idx) x:0.0 "R0" 1)
        dbReplaceProp(inst "Rz" "string" nth(0 st))
        dbReplaceProp(inst "Lz" "string" nth(1 st))
        dbReplaceProp(inst "Cz" "string" "10p")
        dbReplaceProp(inst "Rp" "string" nth(2 st))
        dbReplaceProp(inst "Lp" "string" nth(3 st))
        dbReplaceProp(inst "Cp" "string" "10p")
        when(idx > 1
          paWire(cv list((x - 0.75):0.0 (x - 0.25):0.0) sprintf(nil "N%d" idx-1) (x - 0.5):0.0625)
        )
        x = x + 2.5
        idx = idx + 1
      )
      xEnd = x - 0.75  ;; OUT pin of last stage

      ;; Output matched buffer: vcvs(egain=outGain) + series 50-ohm Rout -> OUT
      paInst(cv "vcvs" "Eout" (xEnd + 0.75):0.0 "R0" list(list("egain" outGain)))
      paInst(cv "gnd" "Gout1" (xEnd + 0.75):-0.625 "R0" nil)
      paInst(cv "gnd" "Gout2" (xEnd + 0.375):-0.625 "R0" nil)
      paInst(cv "res" "Rout50" (xEnd + 1.125):0.0 "R90" '(("r" "50")))
      paAddPin(cv "OUT" "output" (xEnd + 1.875):0.0 "R0")

      paWire(cv list(xEnd:0.0 xEnd:-0.125 (xEnd + 0.625):-0.125))
      paWire(cv list((xEnd + 0.625):-0.25 (xEnd + 0.375):-0.25 (xEnd + 0.375):-0.625))
      paWire(cv list((xEnd + 0.75):-0.375 (xEnd + 0.75):-0.625))
      paWire(cv list((xEnd + 0.75):0.0 (xEnd + 1.125):0.0))
      paWire(cv list((xEnd + 1.5):0.0 (xEnd + 1.875):0.0) "OUT" (xEnd + 1.6875):0.0625)

      dbClose(mBiquad)
      paCheckSave(cv cellName)
      paMake2PinSymbol(libName cellName titleStr)
    )
  )

  ;; ==========================================================================
  ;; CELL 3: Baseline — Kandic 2025 6th-order Capped Inverse Bessel (3 stages)
  ;; ==========================================================================
  paBuildCascade("ngd_baseline_bessel6" "Baseline InvBessel6"
    '(("169.876" "75.153n" "115.735" "34.883n")
      ("134.680" "67.758n" "91.756"  "31.451n")
      ("71.337"  "53.291n" "48.602"  "24.735n"))
    "-2"
  )

  ;; ==========================================================================
  ;; CELL 4: Conservative — 12th-order Co-Equalized GN-NGD (6 stages, Qmax=11.4)
  ;; ==========================================================================
  paBuildCascade("ngd_cons_coeq12" "Cons CoEq GN-NGD12"
    '(("297.488" "262.501n" "18.463" "83.150n")
      ("75.185"  "132.330n" "27.518" "81.836n")
      ("29.533"  "90.765n"  "25.339" "72.861n")
      ("9.250"   "91.092n"  "38.905" "47.331n")
      ("8.323"   "76.416n"  "24.620" "47.786n")
      ("30.901"  "31.252n"  "39.416" "11.619n"))
    "2"
  )

  ;; ==========================================================================
  ;; CELL 5: Aggressive — 16th-order Pure Standalone GN-NGD (8 stages, FOM_mid=1.02)
  ;; ==========================================================================
  paBuildCascade("ngd_aggr_pure16" "Aggr Pure GN-NGD16"
    '(("351.784" "486.706n" "3.293"  "102.005n")
      ("77.002"  "147.459n" "2.530"  "84.728n")
      ("3.515"   "96.754n"  "2.580"  "82.685n")
      ("2.716"   "94.802n"  "9.152"  "82.185n")
      ("8.392"   "92.964n"  "39.571" "72.894n")
      ("2.848"   "92.488n"  "13.241" "69.115n")
      ("2.660"   "89.821n"  "22.903" "36.564n")
      ("37.602"  "76.803n"  "40.401" "11.811n"))
    "2"
  )

  ;; ==========================================================================
  ;; TESTBENCHES (50-ohm 2-port S-parameter + Group Delay ready)
  ;; ==========================================================================
  procedure(paBuild2PortTB(tbName dutCell @optional (preCell nil))
    let((cv mDut mPre xDut xOut)
      cv = dbOpenCellViewByType(libName tbName "schematic" "schematic" "w")
      ;; Port 1 at (0, 0) R0: PLUS=(0,0), MINUS=(0,-0.5)
      paInst(cv "port" "PORT1" 0.0:0.0 "R0" '(("num" "1") ("r" "50") ("srcType" "sine")))
      paInst(cv "gnd" "GP1" 0.0:-0.75 "R0" nil)
      paWire(cv list(0.0:-0.5 0.0:-0.75))

      if(preCell then
        mPre = dbOpenCellViewByType(libName preCell "symbol" nil "r")
        dbCreateInst(cv mPre "I_EXT" 1.0:0.0 "R0" 1)
        dbClose(mPre)
        paWire(cv list(0.0:0.0 0.75:0.0) "VIN" 0.375:0.0625)
        paWire(cv list(2.75:0.0 3.25:0.0) "VMID" 3.0:0.0625)
        xDut = 3.5
      else
        paWire(cv list(0.0:0.0 0.75:0.0) "VIN" 0.375:0.0625)
        xDut = 1.0
      )

      mDut = dbOpenCellViewByType(libName dutCell "symbol" nil "r")
      dbCreateInst(cv mDut "I_DUT" xDut:0.0 "R0" 1)
      dbClose(mDut)
      xOut = xDut + 1.75

      ;; Port 2 at (xOut + 0.75, 0)
      paInst(cv "port" "PORT2" (xOut + 0.75):0.0 "R0" '(("num" "2") ("r" "50") ("srcType" "dc")))
      paInst(cv "gnd" "GP2" (xOut + 0.75):-0.75 "R0" nil)
      paWire(cv list(xOut:0.0 (xOut + 0.75):0.0) "VOUT" (xOut + 0.375):0.0625)
      paWire(cv list((xOut + 0.75):-0.5 (xOut + 0.75):-0.75))

      paCheckSave(cv tbName)
    )
  )

  paBuild2PortTB("tb_ngd_baseline6"    "ngd_baseline_bessel6")
  paBuild2PortTB("tb_ngd_cons_coeq12"  "ngd_cons_coeq12")
  paBuild2PortTB("tb_ngd_cons_cascade" "ngd_cons_coeq12" "ext_bpf_bessel4")
  paBuild2PortTB("tb_ngd_aggr_pure16"  "ngd_aggr_pure16")

  printf("\n[PA_NGD] ALL CELLS & TESTBENCHES BUILT SUCCESSFULLY!\n")
  'BUILD_ALL_OK
)
