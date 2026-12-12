#!/usr/bin/env bash
# Run from this study inside an ASRC checkout with the sibling evidence archives.
set -euo pipefail
cd "$(dirname "$0")"
T="$(pwd)"
N="$T/../wing_corridors_20261212"
D="$T/../wing_steering_20261212"
P="$T/../wing_access_20261211"
unset ASRC_FREE_M6
export J
J="$(mktemp -d)"
export PYTHONPATH="$T:$N:$D:$P:$T/../wing_three_port_20261202${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1
printf 'Simulation scratch in %s\n' "$J"
python "$P/prepare.py"
mkdir -p "$J/free" "$J/shifts"
mode="${1:---check}"
case "$mode" in
  --resolve|--check)
    python -c 'from underside import prepare_frame; prepare_frame()'
    python evidence.py "$mode" --bench
    python - "$mode" <<'PY'
import sys
from evidence import certified
from sorties import assemble
w,g,t,v,e=certified(True,replay=True,full=sys.argv[1]=="--resolve")
assemble(w,g,v)
PY
    python check_series.py --axis
    python check_limits.py
    python check_replay.py
    exit 0
    ;;
  --search)
    if [[ -e results/upward/receipts.json.gz ]]; then
        echo 'Run --search in a disposable copy with the current study results moved aside.' >&2
        exit 2
    fi
    ;;
  *) echo 'Use --check, --resolve or --search.' >&2; exit 2 ;;
esac
mkdir -p results/{fixed,bench,upward}
# Historical orientation controls. These do not enter the underside totals.
python fixed.py 35,40
python variable.py 35,40 0,1 034=030 042=046 024=020 052=050 056=060 028=026 048=046 038=030 036=030 040=046 032=030 044=046
python withdraw.py plan A1-024_35N_A1-020_1 A1-034_35N_A1-030_0 A1-034_35N_A1-030_1 A1-034_40N_A1-030_0 A1-038_35N_A1-030_0 A1-038_35N_A1-030_1 A1-042_35N_A1-046_0 A1-042_35N_A1-046_1 A1-042_40N_A1-046_0 A1-024_40N_A1-020_1 A1-034_40N_A1-030_1 A1-042_40N_A1-046_1 A1-048_40N_A1-046_0
python escape.py A1-034_35N_A1-030_1 A1-042_35N_A1-046_1 A1-024_35N_A1-020_1 A1-034_35N_A1-030_0 A1-042_35N_A1-046_0
mapfile -t bench < <(find "$J/free" -type f -name 'A1-*.json' -printf '%f\n' | sed 's/\.json$//' | grep -Ev '^A1-(038|034|042|024)' | sort)
python nudge.py --power 12 "${bench[@]}"
python withdraw.py check A1-038_35N_A1-030_0_r A1-034_40N_A1-030_1_r
python evidence.py --bench
# Orient the CAD, evaluate both circular passages and solve loaded positions.
python underside.py
python upfit.py 030 027 033 036 --modes 1,0
python upfit.py 039 042 045 048 051 054 057 060 063 036 033 030 --cap inf --modes 1
python angle_bank.py
python open_search.py
python open_search.py --rank 1 A2-045
# The 40 N anchor was originally solved during the earlier pilot.
python upwalk.py --refined --qp A2-030_40N_up2_027_1
python upwalk.py --refined --qp --aim --tag aim --retreat 9 --feed 2.5 --step 2.6 A2-030_40N_up2_027_1 A2-027_40N_up2_027_1 A2-039_infN_up2_027_1 A2-042_infN_up2_027_1 A2-045_infN_rank1p2m1 A1-016_infN_rank0p1m1 A1-026_infN_rank0p1m1 A2-027_infN_rank0p1m1 A2-018_infN_rank0p1m1 A2-008_infN_rank0p1m1 A1-015_infN_rank0p2m1 A2-016_infN_rank0p1m1 A1-025_infN_rank0p1m1 A1-011_infN_rank0p1m1 A1-014_infN_rank0p1m1 A1-012_infN_rank0p1m1
python prove_up.py A2-030_40N_up2_027_1_aim A2-039_infN_up2_027_1_aim
python extend_up.py 033 036 039
python extend_up.py --tag high 027 024
python extend_up.py 021 018 015 012 009 006 003 --tag row --shorten 260 --resume high_A2-030_A2-027_0.json high_A2-027_A2-024_0.json
python extend_up.py --src A2-039_infN_up2_027_1_aim --tag bend 042 045
python extend_up.py --src A2-042_infN_up2_027_1_aim --tag deeper 045 048 051 054 057 060 063
python train.py --tag far high_A2-030_A2-027_0.json high_A2-027_A2-024_0.json row_A2-024_A2-021_0.json
python train.py --tag short near_A2-030_A2-033_0.json near_A2-033_A2-036_0.json
python train.py --shorten 0 --tag low --src A2-039_infN_up2_027_1_aim bend_A2-039_A2-042_0.json
python train.py --tag bore --preceding A2-021_infN_far row_A2-021_A2-018_0.json row_A2-018_A2-015_0.json row_A2-015_A2-012_0.json row_A2-012_A2-009_0.json row_A2-009_A2-006_0.json row_A2-006_A2-003_0.json
python join_test.py
python follow.py
python confirm_train.py A2-027_infN_far A2-024_infN_far A2-021_infN_far A2-033_infN_short A2-036_infN_short A2-018_infN_bore A2-015_infN_bore A2-012_infN_bore A2-009_infN_bore A2-006_infN_bore A2-003_infN_bore A2-042_infN_low
# The two upper screens are now both removed. This environment flag is
# process-local and leaves the parent studies and hardware controls untouched.
export ASRC_FREE_M6=1
python open_search.py
python upwalk.py --refined --qp --aim --tag free --retreat 9 --feed 2.5 --step 2.6 A2-045_infN_unb0p2m1 A1-023_infN_unb0p2m1 A1-039_infN_unb0p1m1 A1-047_infN_unb0p1m1
python bend_extension.py A2-{045..063..3}
python prove_up.py A2-016_infN_rank0p1m1_aim
python prove_up.py --fine A2-016_infN_rank0p1m1_aim
python prove_up.py A2-045_infN_unb0p2m1_free A1-023_infN_unb0p2m1_free A1-047_infN_unb0p1m1_free
python bend_extension.py --proposal --tag left --src A2-016_infN_rank0p1m1_aim A2-{019..043..3}
python bend_extension.py --proposal --tag top --src A2-016_infN_rank0p1m1_aim A2-013 A2-010 A2-007
python bend_extension.py --proposal --tag deep --src A2-045_infN_unb0p2m1_free A2-{048..063..3}
python bend_extension.py --proposal --tag climb --src A1-023_infN_unb0p2m1_free A1-019 A1-015 A1-011
python bend_extension.py --proposal --tag descend --src A1-023_infN_unb0p2m1_free A1-027 A1-031 A1-035 A1-039 A1-043
python -u bend_extension.py --proposal --src A1-047_infN_unb0p1m1_free --tag reverse --advance 140 A1-043 A1-039 A1-035
python -u bend_extension.py --proposal --src A1-023_infN_unb0p2m1_free --advance 140 --variant shifted_ --tag climb A1-011 A1-007 A1-003 --resume climb_A1-023_A1-019_ordinary.json climb_A1-019_A1-015_ordinary.json
python -u bend_extension.py --proposal --src A2-016_infN_rank0p1m1_aim --advance 140 --variant shifted_ --tag top A2-007 A2-004 A2-001 --resume top_A2-016_A2-013_ordinary.json top_A2-013_A2-010_ordinary.json
if [[ -f "$J/verified/A1-023_infN_unb0p2m1_free.json" ]]; then
    python connect.py --advance 140 --exclude A1-035,A1-003 plan A1-023_infN_unb0p2m1_free climb descend
    python connect.py --advance 140 --exclude A1-035,A1-003 verify A1-023_infN_unb0p2m1_free climb descend
fi
if [[ -f "$J/verified/A1-047_infN_unb0p1m1_free.json" ]]; then
    python connect.py --advance 140 plan A1-047_infN_unb0p1m1_free reverse
    python connect.py --advance 140 verify A1-047_infN_unb0p1m1_free reverse
fi
if [[ -f "$J/verified/A2-016_infN_rank0p1m1_aim.json" ]]; then
    python connect.py --advance 140 plan A2-016_infN_rank0p1m1_aim left top
    python connect.py --advance 140 verify A2-016_infN_rank0p1m1_aim left top
fi
if [[ -f "$J/verified/A2-045_infN_unb0p2m1_free.json" ]]; then
    python connect.py --advance 0 plan A2-045_infN_unb0p2m1_free deep
    python connect.py --advance 0 verify A2-045_infN_unb0p2m1_free deep
fi
unset ASRC_FREE_M6
python build.py
python check_series.py --record --axis
python check_limits.py --record
python check_replay.py --record
python report_tables.py
