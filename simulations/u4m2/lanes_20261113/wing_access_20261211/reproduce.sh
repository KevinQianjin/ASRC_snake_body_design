#!/usr/bin/env bash
# Run from a disposable copy of this directory inside the ASRC repository.
# Use a fresh scratch tree for the full search. Only this study's results are replaced.
set -euo pipefail
cd "$(dirname "$0")"
export J
J=$(mktemp -d)
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONUNBUFFERED=1
printf 'Study scratch directory %s\n' "$J"
python prepare.py
python common.py

# Start from the six previously loaded poses. Preserve the first rejected support.
python retrieval.py
python certify.py A2-007_initial
python retrieval.py A3-001 A1-045 --refresh 1 --step 1.3 --retreat 22 --suffix fresh
python rotate_support.py A2-007_initial
python certify.py A3-001_fresh
python sweep.py
python track.py
python sweep.py --power 10 --only A1-045 A1-037 A1-041 A1-049 A1-053 A3-022 A2-004 A2-002 A2-001 A1-079 A1-080 A1-073 A1-075 A1-077 A1-078
python refit.py A1-040 A1-003 A1-076 A3-022 A1-045 A1-049 A1-037 A1-041 A1-053 A1-073 A1-075 A1-077 A1-078 A2-002 A2-004 A2-001
python hold_walk.py A3-022_locked0 A1-045_locked0
python rotate_support.py A1-045_locked0_exit
python hold_walk.py A2-002_locked0 A1-041_locked1 A1-049_locked0 A1-073_locked0 --rebalance
python borrow.py partial_A3-022_locked0_exit A3-022 --power 14
python borrow.py A1-045_locked0_exit A1-037 A1-041 A1-049 A1-053 A1-073 A1-077 --power 10
python mirror.py A1-045_locked0_exit_s
python borrow.py A1-045_locked0_exit_s_mirror A1-037 A1-041 A1-049 A1-053 --power 11
python certify.py A1-037_from_A1-045_locked0_exit_s_mirror_-1_0
python refit.py --prefix shaft --rate .25 --bounded --count 1 A1-024 A1-040 A1-003 A1-076 A1-060 A1-016 A1-034 A1-046 A1-072 A1-026 A1-030 A2-001 A3-022 A1-037 A1-053
python advance.py A3-022_locked0 A2-006 A2-009 A2-012 A2-004_locked1
python rotate_support.py A2-004_locked1_look A1-037_from_A1-045_locked0_exit_s_mirror_-1_0 A1-049_from_A1-045_locked0_exit_-1_0
python borrow.py A1-041_locked1_exit_s A1-053 A1-073 A1-077 --power 12
python advance.py A3-022_shaft0 A1-073_locked0 --horizon 480 --weight 3 --retreat 18 --refresh 1 --limit 32 --suffix wide

# Allow the final viewing pose to vary, then propagate whole trajectories.
python free_pose.py A1-024 A1-040 A1-076 A1-003 A3-022 A1-053 A1-077 A1-075 A1-078 A2-001 A2-006 A2-009 A2-012
python free_pose.py --lower
python hold_walk.py A1-006_free0 --rebalance
python advance.py A1-006_free0 A1-073_locked0 A1-054_free0 A1-066_free0 --horizon 675 --weight 1 --retreat 8 --refresh 1 --bend 25 --limit 36 --suffix bend
python rotate_support.py A1-006_free0_bend
python free_pose.py A2-006 A2-009 A2-012 A2-001 --count 2 --align --tag centered
python ribbon.py A1-006_free0_bend
python family.py 'A1-*_from_A1-006_free0_bend*_[01]'
python ribbon.py partial_A1-054_free0_bend
python borrow.py partial_A1-054_free0_bend A1-054 --power 13
python borrow.py partial_A3-022_shaft0_wide A3-022 --power 13
python family.py 'A1-*_from_partial_A1-054_free0_bend*_[012]' 'A3-022_from_partial_A3-022_shaft0_wide_-1_[012]'
python borrow.py A1-006_free0_bend_mirror A1-074 A1-050 --power 14
python borrow.py partial_A1-054_free0_bend A1-074 --power 13
python family.py 'A1-074_from*_[012]' 'A1-050_from*_[012]'

# Diagnostic only. These alternate rear-bound calculations grant no route credit.
python throat.py
side='A2-006_centered0 A2-009_centered0 A2-012_centered0'
python advance.py $side --horizon 100 --weight 4 --retreat 19 --refresh 3 --limit 50 --suffix thread --bend 8 --circle
python advance.py $side --horizon 100 --weight 4 --retreat 19 --refresh 3 --limit 50 --suffix refined --bend 8 --circle --refined
python advance.py $side --horizon 95 --weight 4 --retreat 17 --refresh 3 --limit 50 --suffix bias --bend 8 --circle --refined --bias 1.65
python advance.py $side --horizon 110 --weight 2.5 --retreat 17 --refresh 2 --limit 65 --suffix lift --bend 12 --circle --refined --bias 1.8 --locked
python advance.py A3-022_shaft0 --horizon 480 --weight 3 --retreat 18 --refresh 1 --limit 38 --suffix length --locked
python advance.py A3-022_shaft0 --resume A3-022_shaft0_length --horizon 155 --weight 3 --retreat 21 --refresh 1 --limit 60 --bend 18 --locked --suffix continuation
python advance.py A3-022_shaft0 --resume A3-022_shaft0_continuation --horizon 620 --weight .25 --retreat 7 --refresh 1 --limit 31 --bend 15 --wall 8 --locked --suffix release

# Reconstruct promising dense placements at full gravity.
python promote.py A1-053 A1-073 A1-077
python advance.py A1-053_audit5 A1-073_audit5 A1-077_audit0 A1-053_audit2 A1-073_audit1 --horizon 600 --weight 1 --retreat 12 --refresh 2 --limit 30 --bend 23 --locked --suffix elastic
python family.py 'A1-053_audit5_elastic' 'A1-053_audit2_elastic'
python borrow.py A1-053_audit2_elastic A1-073 A1-077 A1-075 A1-078 --power 12
python neighbours.py A1-008 A1-016 A1-022 A1-024 A1-038 A1-050 A1-060 A1-068 A1-072 A2-003 A2-030 A2-057 A1-077 A3-022
python advance.py A1-077_near_A1-053_6 --horizon 600 --weight 1 --retreat 12 --refresh 2 --limit 36 --bend 23 --locked --suffix follow
python advance.py A3-022_near_A3-001_11 --horizon 420 --weight 1 --retreat 12 --refresh 2 --limit 48 --bend 12 --locked --suffix follow
python family.py A3-022_near_A3-001_11_follow
python neighbours.py A1-073 A1-075 A1-078 A1-079 A1-080 A2-001 A1-003 --sources 2
python advance.py A1-075_near_A1-053_12 A1-078_near_A1-053_13 --horizon 600 --weight 1 --retreat 12 --refresh 2 --limit 36 --bend 23 --locked --suffix follow
python family.py 'A1-07*_near_*_follow'
python borrow.py A1-078_near_A1-053_13_follow A1-075 A1-077 A1-073 --power 12
python family.py 'A1-075_from_A1-078_near_A1-053_13_follow_-1_[012]'
python borrow.py A1-078_near_A1-053_13_follow A1-078 --power 13
python family.py 'A1-078_from_A1-078_near_A1-053_13_follow_-1_[012]'
python shortcut.py
if test -f "$J/proposals/A1-078_shortcut.npz"
then
    python certify.py A1-078_shortcut
fi
python assemble.py
python unresolved.py
python replay.py
python coverage_map.py
python verify_release.py --resolve A2-008
python check_viewer.py

python audit_tables.py
python brief.py
