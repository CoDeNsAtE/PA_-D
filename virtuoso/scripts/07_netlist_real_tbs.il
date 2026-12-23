;; ============================================================================
;; 07_netlist_real_tbs.il — Generate Spectre OA netlists for all 5 realistic TBs
;; ============================================================================
paRealNetLog = ""

foreach(tb '("tb_ngd_cons_real" "tb_ngd_cons_cascade_real" "tb_ngd_aggr_real")
  simulator('spectre)
  design("PA_NGD" tb "schematic")
  resultsDir(strcat(getWorkingDir() "/sim_PA_NGD_real/" tb))
  analysis('sp ?ports '("/PORT1" "/PORT2") ?start "0.1M" ?stop "450M" ?step "0.5M" ?donoise "yes" ?oprobe "/PORT2" ?iprobe "/PORT1")
  createNetlist(?recreateAll t)
  paRealNetLog = strcat(paRealNetLog sprintf(nil "[NETLIST OK] %s\n" tb))
)

foreach(tb '("tb_stb_cons_real" "tb_stb_aggr_real")
  simulator('spectre)
  design("PA_NGD" tb "schematic")
  resultsDir(strcat(getWorkingDir() "/sim_PA_NGD_real/" tb))
  analysis('stb ?start "1M" ?stop "30G" ?dec "100" ?probe "/IPRB0")
  createNetlist(?recreateAll t)
  paRealNetLog = strcat(paRealNetLog sprintf(nil "[NETLIST OK] %s\n" tb))
)
