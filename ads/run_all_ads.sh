#!/bin/bash
export HPEESOF_DIR=/opt/ADS2022
export ADS_LICENSE_FILE=27009@mst002
export PATH=$HPEESOF_DIR/bin:$PATH
. sim-bootscript.sh >/dev/null 2>&1
set -e

BASE=~/workspace/ads_PA_NGD
RUN=$BASE/run
mkdir -p "$RUN" "$BASE/parsed"
cd "$RUN"

NETS=(
  ads_sp_cons12
  ads_sp_cons12_3db
  ads_sp_ultra16
  ads_sp_cons12_cascade
  ads_hb_p1db
  ads_hb_iip3
  ads_env_wifi7_3p50
  ads_env_wifi7_3p40
  ads_env_wifi7_3p60
  ads_env_wifi7_zoom
  ads_mc_tight_0p5pct
  ads_mc_std_1p0pct
)

echo "=== Running Keysight ADS 2022 (hpeesofsim) Board-Level Verification Suite ==="
for name in "${NETS[@]}"; do
  net="$BASE/netlists/${name}.net"
  if [ -f "$net" ]; then
    echo "--- [ADS] $name ---"
    hpeesofsim "$net" > "${name}.log" 2>&1
    rc=$?
    tail -n 8 "${name}.log" | grep -E "Total stopwatch|finished|Error|Warning" || true
    if [ $rc -ne 0 ]; then
      echo "ERROR in $name (rc=$rc):"
      tail -n 30 "${name}.log"
      exit $rc
    fi
  fi
done

echo "=== Parsing ADS datasets on mst002 ==="
/opt/mentor/calibre2022.2/aoj_cal_2022.2_38.20/bin/python3 "$BASE/remote_parse_ads.py"
echo "=== ALL ADS SIMULATIONS & PARSING COMPLETED SUCCESSFULLY ==="
