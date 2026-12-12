#!/usr/bin/env bash
# Run in a disposable checkout. No earlier result folder is written.
set -euo pipefail
cd "$(dirname "$0")"
if (( $# > 0 )) && [[ "$1" != "--resolve" && ( "$1" != "--check" || $# != 1 ) ]]; then
    echo "Usage: bash reproduce.sh [--check | --resolve [ID ...]]" >&2
    exit 2
fi
D="$(pwd)"
P="$D/../wing_access_20261211"
export J
J="$(mktemp -d)"
export PYTHONPATH="$D:$P:$D/../wing_three_port_20261202${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1
printf 'Search and verification checkpoints in %s\n' "$J"
python setup_study.py
if [[ "${1:-}" = "--check" || "${1:-}" = "--resolve" ]]; then
    python aggregate.py "$@"
    exit 0
fi
python adapter.py
for s in base_A1-075 base_A1-078; do
    python "$P/borrow.py" "$s" A1-073 A1-077 --power 13
done
pairs=(A1-073=base_A1-075 A1-077=base_A1-078 A1-008=base_A1-006 A1-056=base_A1-054 A1-050=base_A1-054 A1-022=base_A1-018 A1-003=base_A1-006 A1-076=base_A1-074)
python window_search.py "${pairs[@]}" --limit 4
upper=(A1-073_win_base_A1-075_0_0 A1-077_win_base_A1-078_0_9)
python "$P/advance.py" "${upper[@]}" --horizon 600 --weight 1 --retreat 12 --refresh 2 --limit 40 --bend 23 --locked --suffix drive
python "$P/advance.py" "${upper[@]}" A1-073_audit0 A1-073_audit4 A1-073_audit6 A1-077_audit0 --horizon 375 --weight 2.5 --retreat 12 --refresh 1 --limit 56 --bend 22 --wall 7 --locked --suffix curve
python steer.py "${pairs[@]}" --limit 10
python steer.py A1-073=base_A1-075 A1-056=base_A1-054 A1-060=base_A1-058 A1-004=base_A1-006 A1-008=base_A1-010 A1-072=base_A1-070 --reserve 5.59 --tag align --limit 18
python "$P/certify.py" A1-077_turn_base_A1-078_0
python extend.py A1-003_turn_base_A1-006_0 A1-073_align_base_A1-075_0
python links.py A1-003_turn_base_A1-006_0
python extend.py A1-003_link_base_A1-006_2
python "$P/family.py" A1-003_link_base_A1-006_2

# Capture fit, local yaw perturbations and withdrawal.
u8=partial_A1-008_align_base_A1-010_0
u56=partial_A1-056_align_base_A1-054_0
u60=partial_A1-060_align_base_A1-058_0
u72=partial_A1-072_align_base_A1-070_0
python fixtures.py "$u8=A1-008,A1-004,A1-012,A1-016,A1-020" "$u72=A1-072,A1-076,A1-068,A1-064" "$u60=A1-060,A1-056,A1-052,A1-048" --power 14
python fit_window.py "A1-008=$u8" "A1-056=$u56" "A1-060=$u60" "A1-072=$u72" A1-050=base_A1-054 A1-022=base_A1-018 A2-001=base_A2-004 A2-001=base_A2-007
python shift.py 'A1-008_joint_clip*' 'A1-008_joint_ideal*' 'A1-056_joint_clip*' 'A1-056_joint_ideal*' 'A1-060_joint_clip*' 'A1-060_joint_ideal*' --power 12
python shift.py 'A1-008_joint_clip*' 'A1-060_joint_clip*' 'A1-072_joint_ideal*' 'A1-072_joint_clip*' 'A1-060_joint_ideal*' --reserve 5.28 --power 10 --tag hold
holds=(A1-008_joint_clip_partial_A1-008_align_base_A1-010_0_5_hold_110 A1-060_joint_clip_partial_A1-060_align_base_A1-058_0_5_hold_1009 A1-072_joint_ideal_partial_A1-072_align_base_A1-070_0_5_hold_83)
python "$P/advance.py" A1-050_joint_clip_base_A1-054 "${holds[@]}" --horizon 675 --weight 1 --retreat 8 --refresh 1 --bend 25 --limit 36 --locked --suffix reach
p50=A1-050_joint_clip_base_A1-054_reach
python "$P/family.py" "$p50"
python fixtures.py "$p50=A1-046,A1-042,A1-038,A1-034,A1-030,A1-026,A1-022,A1-048,A1-052" --power 12
python exit_fit.py "${holds[@]}"
p60="partial_${holds[1]}_reach"
python trim_path.py "$p60=A1-060,A1-056,A1-064" "partial_${holds[0]}_box=A1-008,A1-004,A1-012" --power 10
python "$P/family.py" 'A1-06*_trim_partial_*_reach_[01]'
python "$P/mirror.py" "$p60"
python trim_path.py "$p60=A1-068,A1-072,A1-076" "${p60}_mirror=A1-016,A1-012,A1-020,A1-024,A1-008,A1-004" --power 8 --limit 3
python "$P/family.py" 'A1-0*_trim_partial_*_reach_mirror_[012]'
python "$P/family.py" 'A1-068_trim_partial_*_reach_[012]' 'A1-07*_trim_partial_*_reach_[012]'
python fit_window.py "A1-046=$p50" "A1-042=$p50" "A1-038=$p50" A1-022=base_A1-014 A1-026=base_A1-018 A1-004=partial_A1-004_align_base_A1-006_0 --tag middle

# The first terminal attempts are expected to be rejected. Use their actual
# failure to construct a staged approach, then independently test each one.
python terminal.py 'A1-064_trim_*_reach_0' 'A1-004_trim_*_mirror_0' --profile
ramp="A1-064_trim_${p60}_0_ramp"
python "$P/family.py" "$ramp"
python compare.py
python spread.py "$ramp" 'A1-068_trim_*_reach_[012]' 'A1-07*_trim_*_reach_[012]' 'A1-0*_trim_*_reach_mirror_[012]'
python "$P/family.py" 'A1-068*_detour' 'A1-07*_detour' 'A1-0*_mirror_?_detour'
python spread.py "$ramp" 'A1-060_trim_*_reach_[01]'
rail="A1-060_trim_${p60}_1_detour"
python rail_fit.py "$rail"
python "$P/certify.py" "${rail}_rail"
python stroke.py "$rail"
python "$P/certify.py" "${rail}_short"

# Further access tests on both native panels.
python shift.py 'A2-001_joint_clip_base_A2-004_*' 'A2-001_joint_ideal_base_A2-004_*' 'A2-001_joint_clip_base_A2-007_*' 'A2-001_joint_ideal_base_A2-007_*' 'A1-046_middle*' 'A1-022_joint_clip*' --reserve 5.28 --power 11 --tag inspect --limit 4
a2=A2-001_joint_clip_base_A2-007_4_inspect_2219
mid=A1-022_joint_clip_base_A1-018_3_inspect_3035
python exit_fit.py "$a2" "$mid" --horizon 675 --weight 1 --retreat 8 --bend 25 --tag detour
python "$P/family.py" 'A2-001_joint*detour' 'A1-022_joint*detour'
python trim_path.py "partial_${mid}_detour=A1-022,A1-026,A1-030,A1-034" --power 10 --limit 3
python exit_fit.py "$mid" --tag long --horizon 520 --weight 3.1 --retreat 16 --wall 1.9 --bend 21 --limit 40
python exit_fit.py "$mid" --tag drift --horizon 1000 --weight 0.52 --retreat 9 --wall .8 --bend 20 --limit 38

python screen_open.py
python aggregate.py
python coverage_map.py
python brief.py
python check_viewer.py
python audit_tables.py
(
    cd results
    find . -maxdepth 1 -type f ! -name SHA256SUMS -printf '%f\n' | LC_ALL=C sort | xargs sha256sum > SHA256SUMS
    sha256sum -c SHA256SUMS
)
