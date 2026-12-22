;; ============================================================================
;; 03_audit_and_run_spectre.il — Audit PA_NGD schematics (schCheck), export
;; real Spectre netlists from Virtuoso OA via Ocean, and run Spectre SP!
;; ============================================================================

let((lib cells reportFp simRoot tbs)
  lib = "PA_NGD"
  cells = '("ngd_biquad_stage" "ext_bpf_bessel4" "ngd_baseline_bessel6"
            "ngd_cons_coeq12" "ngd_aggr_pure16"
            "tb_ngd_baseline6" "tb_ngd_cons_coeq12"
            "tb_ngd_cons_cascade" "tb_ngd_aggr_pure16")

  simRoot = "/home/yjs26216899/workspace/sim_PA_NGD"
  system(strcat("mkdir -p " simRoot))

  reportFp = outfile(strcat(simRoot "/audit_report.txt") "w")
  fprintf(reportFp "=== PA_NGD Schematic Audit (schCheck) ===\n")
  foreach(c cells
    let((cv res)
      cv = dbOpenCellViewByType(lib c "schematic" nil "a")
      res = schCheck(cv)
      dbSave(cv)
      dbClose(cv)
      fprintf(reportFp "  %-24s : errors=%d warnings=%d\n" c car(res) cadr(res))
    )
  )
  drain(reportFp)

  ;; Open ngd_biquad_stage for visual inspection
  errset(
    let((win)
      win = deOpenCellView(lib "ngd_biquad_stage" "schematic" "schematic" nil "r")
      when(win hiZoomAbsoluteScale(win 0.9))
    )
    t
  )

  ;; Export Spectre netlists from Virtuoso OA via Ocean & run Spectre SP
  tbs = '("tb_ngd_baseline6" "tb_ngd_cons_coeq12" "tb_ngd_cons_cascade" "tb_ngd_aggr_pure16")
  foreach(tb tbs
    let((rdir res)
      rdir = strcat(simRoot "/" tb)
      system(strcat("mkdir -p " rdir))
      res = errset(
        let((netPath)
          simulator('spectre)
          design(lib tb "schematic")
          resultsDir(rdir)
          analysis('sp ?ports list("/PORT1" "/PORT2")
                       ?start "1M" ?stop "350M" ?step "0.5M"
                       ?donoise "no")
          option('temp "27.0")
          netPath = createNetlist(?recreateAll t)
          fprintf(reportFp "\n[NETLIST] %s -> %s\n" tb netPath)
          drain(reportFp)
          netPath
        )
        t
      )
      unless(res
        fprintf(reportFp "\n[ERR] %s -> %L\n" tb errset.errset)
        drain(reportFp)
      )
    )
  )

  close(reportFp)
  'AUDIT_AND_NETLIST_OK
)
