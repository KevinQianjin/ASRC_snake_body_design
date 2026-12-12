#!/usr/bin/env bash
# Run the full search in a disposable checkout with the sibling studies present.
set -euo pipefail
cd "$(dirname "$0")"
N="$(pwd)"
D="$N/../wing_steering_20261212"
P="$N/../wing_access_20261211"
export J
J="$(mktemp -d)"
export PYTHONPATH="$N:$D:$P:$N/../wing_three_port_20261202${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONUNBUFFERED=1
printf 'Search and verification checkpoints in %s\n' "$J"
python restore.py
if [[ "${1:-}" == "--check" || "${1:-}" == "--resolve" ]]; then
    python publish.py "$@"
    python schedule_index.py --check
    python audit_tables.py
    exit 0
fi
if (( $# )); then echo 'Usage: bash reproduce.sh [--check | --resolve [ID ...]]' >&2; exit 2; fi

arc=(--tag arc --horizon 700 --retreat 7 --weight .85 --bend 32 --wall .75 --limit 42)
python "$D/fit_window.py" A1-016=base_A1-012 A1-020=base_A1-018 A1-022=base_A1-012 A1-052=base_A1-050 A1-056=base_A1-060 A1-046=base_A1-060 A1-079=base_A1-001 A1-080=base_A1-002 A2-003=base_A2-002 A2-006=base_A2-001 A2-009=base_A2-004 A2-012=base_A2-007 --tag fresh
k=A1-022_fresh_clip_base_A1-012
python "$D/exit_fit.py" "$k" "${arc[@]}"
p=${k}_arc
python "$P/family.py" "$p"
python "$P/mirror.py" "$p"
python "$D/trim_path.py" "$p=A1-026,A1-030,A1-034,A1-038,A1-042,A1-046" "${p}_mirror=A1-046,A1-042,A1-038,A1-034,A1-030,A1-026" --power 9 --limit 3
python "$D/shift.py" 'A1-016_fresh_ideal*' 'A1-020_fresh_ideal*' 'A1-052_fresh_clip*' 'A1-056_fresh_ideal*' 'A1-046_fresh*' --tag move --reserve 5.24 --power 12 --limit 4
h16=A1-016_fresh_ideal_base_A1-012_4_move_981
python "$D/exit_fit.py" "$h16" "${arc[@]}"
python "$D/fit_window.py" "A1-026=$p" "A1-030=$p" "A1-046=${p}_mirror" "A1-042=${p}_mirror" A1-020=base_A1-012 A1-016=base_A1-018 A1-052=base_A1-060 A1-056=base_A1-050 "A1-024=$p" "A1-048=${p}_mirror" --tag renew
q=A1-026_renew_clip_${p}
python "$D/exit_fit.py" "$q" "${arc[@]}"
q=${q}_arc
python "$P/family.py" "$q"
python windows.py
python reorient.py A2-{003..063..3} --center
python "$D/fit_window.py" "A1-030=$q" "A1-034=$q" "A1-028=$q" "A1-024=$q" "A1-020=$q" "A1-016=$p" --tag onward
z=A1-030_onward_clip_${q}
python "$D/exit_fit.py" "$z" "${arc[@]}"
z=${z}_arc
python "$P/family.py" "$z"
python reorient.py A1-{079,080,038,040,044,042,046,016,020,024,028,030,032,034,036,048,052,056}
python transit.py A2-018_rotate_rib-1_0 A2-{003,006,009,012}_rotate_rib-2_0
python transit.py A1-080_rotate_oval_0 "A1-016_onward_clip_${p}" "$h16" --length 560 --refresh 1 --feed 7 --horizon 690 --wall 0.82 --weight .91 --bend 27 --limit 32 --tag body
python "$D/exit_fit.py" A1-046_rotate_oval_0 --tag arc --horizon 700 --retreat 7 --weight .85 --bend 32 --wall .75 --limit 40
python "$P/family.py" A1-046_rotate_oval_0_arc
python "$D/trim_path.py" 'partial_A1-080_rotate_oval_0_body=A1-080,A1-079' --power 11 --limit 2
python "$P/family.py" 'A1-080_trim_partial_A1-080_rotate_oval_0_body_[01]'
python "$D/fit_window.py" "A1-034=$z" "A1-038=$z" A1-042=A1-046_rotate_oval_0_arc A1-038=A1-046_rotate_oval_0_arc A1-079=partial_A1-080_rotate_oval_0_body --tag slide
python "$D/exit_fit.py" A1-079_slide_clip_partial_A1-080_rotate_oval_0_body "${arc[@]}"
python bore.py A2-{006,009,012,003}_rotate_rib-2_0 A2-018_rotate_rib-1_0
python "$D/shift.py" 'A1-034_slide*' 'A1-042_slide*' 'A1-038_slide*' 'A1-079_rotate*' 'A1-020_renew*' 'A1-052_renew*' 'A1-056_renew*' 'A1-028_onward*' 'A1-024_onward*' 'A1-048_rotate*' --tag tuned --reserve 5.22 --power 11 --limit 2
python transit.py A2-{006,009,003}_rotate_rib-2_0_normal --tag coax --refresh 2 --feed 18 --horizon 143 --weight 3.5 --bend 17 --limit 56
k=A1-079_rotate_oval_0_6_tuned_814
python transit.py "$k" --tag tip --length 560 --refresh 1 --feed 7 --horizon 690 --wall .82 --weight .91 --bend 27 --limit 37
python "$P/family.py" "${k}_tip"
python "$D/trim_path.py" "${k}_tip=A1-079" --power 12 --limit 3
python "$P/family.py" "A1-079_trim_${k}_tip_*"

python reorient.py A1-{034,042,038,020,056,016,052,024,048,028,044,032,040,036} --first 1 --count 2 --rate .68 --limit 13 --tag other
python posture.py 'A1-042_slide_clip*' 'A1-020_rotate*' 'A1-024_rotate*' 'A1-016_rotate*' 'A1-056_fresh_ideal*' 'A1-028_onward*' 'A1-052_fresh_clip*' "A1-034=$z" A1-048=A1-046_rotate_oval_0_arc
python posture.py A2-{015,021,024,030,033,036,042,045,048}'_rotate*'
python transit.py A2-015_focus_A2-015_rotate_rib-2_0_6 --tag rim --refresh 1 --feed 16 --horizon 125 --weight 3.0 --bend 22 --limit 60
python "$D/shift.py" 'A1-016_other_oval_2_*' 'A1-020_focus*' 'A1-024_focus*' 'A1-016_focus*' 'A1-028_focus*' 'A1-056_focus*' 'A1-052_focus*' 'A1-048_focus*' 'A1-042_focus*' 'A1-052_other_oval_2_*' --tag pivot --reserve 5.34 --power 11 --limit 2
k=A1-016_other_oval_2_5_pivot_166
python "$D/exit_fit.py" "$k" --tag leave --horizon 620 --retreat 8 --weight 1.15 --wall .9 --bend 42 --limit 42
k=${k}_leave
python "$P/family.py" "$k"
python "$P/mirror.py" "$k"
python "$D/fit_window.py" "A1-020=$k" "A1-056=${k}_mirror" "A1-024=$k" "A1-052=${k}_mirror" --tag rail
python "$D/shift.py" 'A1-024_other_oval_1*' 'A1-020_rail*' 'A1-024_rail*' 'A1-052_rail*' 'A1-056_rail*' --tag nudge --reserve 5.32 --power 11 --limit 3
python "$D/trim_path.py" "$k=A1-020,A1-024" "${k}_mirror=A1-056,A1-052,A1-048" --power 11 --limit 2
python reorient.py A2-{021..063..3} --port rib-1 --rate .6 --limit 11 --tag north
python anchor.py "A1-020=$k" "A1-056=${k}_mirror" "A1-034=$z" A1-042=A1-046_rotate_oval_0_arc "A1-024=$k" "A1-052=${k}_mirror"
python "$D/shift.py" 'A1-020_lock*' 'A1-056_lock*' 'A1-034_lock*' 'A1-024_lock*' 'A1-042_lock*' 'A1-052_lock*' --tag fine --reserve 5.28 --power 11 --limit 4
s=A1-020_lock_${k}_0_4_fine_1813
python "$D/exit_fit.py" "$s" --tag retraction --horizon 620 --retreat 8 --weight 1.15 --wall .9 --bend 42 --limit 42
python preload.py "${s}_retraction"
python "$D/exit_fit.py" "$s" --resume "${s}_retraction_offset" --tag approach --horizon 645 --retreat 8 --weight .86 --bend 45 --wall 1.1 --limit 39
s=${s}_approach
python "$P/family.py" "$s"
python "$P/mirror.py" "$s"
python "$D/trim_path.py" "${s}_mirror=A1-056,A1-052" "$s=A1-024" --power 11 --limit 3
python straight_feed.py "${s}_t"
python reflect_fit.py "${s}_mirror"
python reel_fit.py "A1-056=${s}_mirror" "A1-024=$s" "A1-052=${s}_mirror"
python reel_fit.py "A1-056=${s}_mirror" --tag corner
python anchor.py "A1-056=${s}_mirror" "A1-024=$s" "A1-052=${s}_mirror" --tag inward --rotations 0 -1.5 1.5
python "$D/shift.py" 'A1-056_inward*' 'A1-024_inward*' 'A1-052_inward*' --tag around --reserve 5.26 --power 11 --limit 5

python bore.py
python obstruction.py
python refine_exit.py A2-{006,009}_rotate_rib-2_0_normal_coax A2-003_rotate_rib-2_0_centred A2-015_focus_A2-015_rotate_rib-2_0_6_rim A2-012_rotate_rib-2_0_centred A2-018_rotate_rib-1_0_centred
python refine_exit.py A2-003_rotate_rib-2_0_centred_dense --limit 48
python turn_out.py A2-018_rotate_rib-1_0_centred_dense A2-003_rotate_rib-2_0_centred_dense
python passage.py align 66 A2-018_rotate_rib-1_0_centred_dense A2-006_rotate_rib-2_0_normal_coax_dense A2-009_rotate_rib-2_0_normal_coax_dense A2-012_rotate_rib-2_0_centred_dense A2-015_focus_A2-015_rotate_rib-2_0_6_rim_dense
python checkpoints.py
r=partial_A2-003_rotate_rib-2_0_centred_dense_tip
python "$P/family.py" "$r"
python candidate.py "${r}_t"
python interval.py
python rear_bound.py
python dense_proof.py --assemble
python dense_proof.py --verify
python axial_windows.py
python steer_row.py A2-{009..024..3}
python steer_row.py --resume A2-024 A2-{027..063..3}
python steer_row.py --trim A2-027 A2-{030,033,036}
python steer_row.py --narrow A2-027 A2-030
python steer_row.py --oval 024=022 028=026 032=030 034=030 036=030 038=030 040=046 042=046 044=046 048=046 052=050 056=060
python extension.py --assemble A2-006
python chain.py A2-006 A2-{009..024..3}
python chain.py A2-024 A2-027
python extension.py --verify A2-{006..027..3}
python publish.py
python coverage_map.py
python capture_audit.py
python schedule_index.py
python check_viewer.py
python audit_tables.py
python brief.py
(cd results && find . -maxdepth 1 -type f ! -name SHA256SUMS -printf '%f\n' | LC_ALL=C sort | xargs sha256sum >SHA256SUMS && sha256sum -c SHA256SUMS)
