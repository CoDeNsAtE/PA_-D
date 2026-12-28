;; ============================================================================
;; 09_netlist_scheme1_tbs.il — Export exact Virtuoso OA Spectre netlists for
;; all 5 Direct-RF Scheme 1 Testbenches (SP + Noise)
;; ============================================================================
paS1NetLog = ""

foreach(tb '("tb_s1_cons12_bandA" "tb_s1_cons12_cascade_bandA" "tb_s1_aggr16_bandA")
  simulator('spectre)
  design("PA_NGD" tb "schematic")
  resultsDir(strcat(getWorkingDir() "/sim_PA_NGD_scheme1/" tb))
  analysis('sp ?ports '("/PORT1" "/PORT2") ?start "3.05G" ?stop "3.95G" ?step "1M"
               ?donoise "yes" ?oprobe "/PORT2" ?iprobe "/PORT1")
  option('temp "27.0")
  createNetlist(?recreateAll t)
  paS1NetLog = strcat(paS1NetLog sprintf(nil "[NETLIST OK] %s\n" tb))
)

foreach(tb '("tb_s1_cons12_bandB" "tb_s1_cons12_cascade_bandB")
  simulator('spectre)
  design("PA_NGD" tb "schematic")
  resultsDir(strcat(getWorkingDir() "/sim_PA_NGD_scheme1/" tb))
  analysis('sp ?ports '("/PORT1" "/PORT2") ?start "2.0G" ?stop "5.0G" ?step "2M"
               ?donoise "yes" ?oprobe "/PORT2" ?iprobe "/PORT1")
  option('temp "27.0")
  createNetlist(?recreateAll t)
  paS1NetLog = strcat(paS1NetLog sprintf(nil "[NETLIST OK] %s\n" tb))
)

let((fp)
  fp = outfile("/tmp/pa_ngd_scheme1_netlist.log" "w")
  fprintf(fp "%s" paS1NetLog)
  close(fp)
)
'SCHEME1_NETLIST_OK
