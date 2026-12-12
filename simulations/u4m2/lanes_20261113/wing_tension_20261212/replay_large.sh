#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
T="$(pwd)"
export J="$(mktemp -d)"
export PYTHONPATH="$T:$T/../wing_corridors_20261212:$T/../wing_steering_20261212:$T/../wing_access_20261211:$T/../wing_three_port_20261202${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 ASRC_FREE_M6=1
echo "Replay scratch $J"
python ../wing_access_20261211/prepare.py
python - <<'PY'
from main_round import J, DEST, CASES, save, read_gz, restricted, admit, PORT
from underside import prepare_frame
prepare_frame()
w,ports,targets=restricted()
for group in CASES:
    for label,row in read_gz(DEST/(group+".json.gz")).items():
        assert label in CASES[group]
        admit(row,ports[PORT])
        save(J/"receipts"/(label+".json.gz"),[row])
PY
if [[ "${ASRC_RECHECK:-0}" == "1" ]]; then
    python main_round.py upper side
fi
python entry_view.py
python round_view.py
python check_replay.py --large-round --record
