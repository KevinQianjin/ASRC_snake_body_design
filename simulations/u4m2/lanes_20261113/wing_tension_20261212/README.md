# Large round opening only

[Entry orientation](results/large_round/large-round-entry.png) · [Download the offline 3D replay](results/large_round/ASRC-large-round-entry.html) · [Stops](results/large_round/stops.csv) · [Twelve tensions](results/large_round/continuous_tensions.csv) · [Side-opening screen](results/large_round/side_screen.json)

On the three supplied source panels, the larger circular bore is **RIB-1**. The outer, intermediate and restrictive diameters are 97, 96 and 87 mm. The outward normal is down (−Y), gravity acts down and entry is upward. RIB-2 (90, 89 and 80 mm) and the oval are excluded. Rotation is applied to the CAD, targets and port frames together. Tilt is adjustable between setups. One continuous visit keeps the same support and approach angle throughout.

Only **results/large_round/** counts for this configuration. The earlier two-opening and bench studies are retained for provenance. Their totals do not apply here.

## Targeted checkpoint

One entry at 24.73 degrees from vertical covers **A1-039 → A1-043 → A1-047**, then reverses through RIB-1. The three 10 s simulated acquisitions and three 1.5 s settling intervals are included in 71.57 s, versus 142.14 s for separate visits. External setup time is excluded. Only 3 of 168 targets are credited here. The other 165 remain uncredited in this checkpoint.

At 500 g, the computed tensile range is 2.56 to 41.47 N. M6 reaches 100.20 degrees and the minimum swept bound is 5.00 mm. Upper tension and M6 limits were removed for exploration. The previous 30 N and 27 degree references are both exceeded. The simulation does not authorize hardware operation or demonstrate physical thermal detection, full installed-wing access, material survival, fatigue life or dynamic stability.

A second family at 18.36 degrees (A2-016, A2-019, A2-022) passes the native open-panel round-trip checks, but the common approach protrudes through the side opening. At steering edge 14, knot 4, a probe corner extends 11.34 mm past the outer side plane. This is an opening crossing, not a reported collision with solid material. The family is retained in the evidence and excluded from the single-opening replay.

## Reproduction

Source revision 17bffd992778b813bc5512098c68aeeea28f11ea plus this study. Using the sibling simulation dependencies, run `bash replay_large.sh`. Set `ASRC_RECHECK=1` for fresh independent motion verification from the saved loaded traces. The default rebuild checks the saved evidence, opening constraints, exposure poses, shared support, motion continuity, return, timing and replay. Browser tests use Chromium and Playwright.

- [main_round.py](main_round.py) checks all six traces with a singleton gate, keeping the original clearance evaluator of each parent and checking added steering edges in both directions.
- [round_view.py](round_view.py) uses the full-plane bottom rim checks to exclude the second circle. A separate conservative side-plane screen bounds the rear, body and probe near the oval. Long pure translations use swept sub-hulls at up to 5 mm spacing. Steering uses the fine motion allowance and CAD reserve. A probe chord crossing the actual outer oval is recorded as a witness. Negative bounds alone would not establish contact.
- [Continuous schedule](results/large_round/continuous.json), [exposure checks](results/large_round/exposures.csv), [all 168 IDs](results/large_round/fasteners.csv), [browser test](results/large_round/viewer_test.json).

The next search should enforce side containment while solving the A2 approach and retain RIB-1 only. The earlier two-hole workflow is superseded.
