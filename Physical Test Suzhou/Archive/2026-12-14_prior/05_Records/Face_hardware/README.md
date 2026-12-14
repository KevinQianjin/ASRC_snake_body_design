# Stock hardware for the Suzhou bench build

**14 December 2026 · Unloaded fit checks only.** Choose U1 option B only if using the printed retainers. The M5 C6 guide works independently of that choice. M5 is the fifth module. All screws in the first two trials have **M2 × 0.4 mm** threads.

## Order for one C6 and one U1 option B

| Item | First coupon | In the assemblies | Suggested order with spares |
|---|---:|---:|---:|
| M5 C6 socket head cap screw, M2 × 6 mm, cylindrical head | 2 on C01 | 16 | 20 |
| M5 C6 smooth headless solid 304 stainless pin, Ø1 × 6 mm | 1 on C01 | 8 | 10 |
| U1 90° flat countersunk screw, M2 × 8 mm | 2 on T01 | 8 on T08 | 10 |
| Plain M2 hex nut, 4 mm across flats, 1.60 mm thick | 2 on each coupon | 24 combined | 30 |

- For the **C01 trial alone**, use one pin, two socket screws and two nuts. C01 supplies the first A/B pair. Reuse both halves and the undamaged hardware for the first station. Four pinned blades cross two stations. Each of the eight pivots uses two screws and two nuts. The pin is a smooth pivot, with no head, split or thread.
- For **T01 alone**, use two countersunk screws and two nuts. Reuse the undamaged set on T08 or add two more of each to the installed count if keeping the coupon. Option A (P04) uses no U1 retaining screws. With P04 order only the C6 items and 16 installed nuts.
- Measure C6 screw length **under the head**. Check a 3.8 mm diameter × 2 mm head and a 1.5 mm hex socket. Measure the U1 screw **from the top of the head**. Check 90° and a 3.8 mm nominal head. Actual catalogue heads vary. Match the driver to the part. Do not swap the two head styles. No inserts, washers, custom shoulder pins or locknuts are specified for these trials.
- Trial the nut in the printed W tool and B20 pocket. Gauge pin diameter, chamfers and length. Stop for binding, spin, cracking or escape. No assembly torque or in-service locking method has been qualified.

[Buy list](order.csv) · [Stack clearance data](face_clearance.json) · [M5 hardware by station](../../07_M5_C6/Hardware.csv) · [T01 and T08](../../03_Trials/Plates/)

## Defer the seven stack joints

The original seven-joint reference uses 14 each of M2 × 10 mm socket-head screws, plain M2 nuts and Ø2 × 8 mm positioning dowels. They join the base, six bodies and head adapter. These counts are separate from the order above. The 1.9 mm pilot holes require a controlled finish and a fit check. Do not press a 2 mm dowel into an unfinished print. The eight external M3 screws also depend on the actual mounting plates and insert depth.

**New fit warning.** The two module-joint axes on each M disk run close to the raised blade pads. At 0.20 mm above the nominal bearing plane, the nearest material is only 1.88354 mm from the centred axis on B06, B07, B08 and B09. This leaves **−0.01646 mm** radial clearance to a Ø3.8 mm head and **−0.11646 mm** to the inscribed circle of an ideal 4 mm across-flats nut. Changing screw length alone cannot change those footprints. The C6 clamp screws and T08 leaf retainers use different holes.

| Printed disks | Sites screened | Centred envelope result |
|---|---:|---|
| B01, B02, B03, B19 | 8 | No overlap with the two circular footprints in this section |
| B06, B07, B08, B09 | 8 | Both footprints intersect the raised material at every site |

[Reproduce the section](check_faces.py) with Python 3.12 and the versions in [face_clearance.json](face_clearance.json) from the full repository. Run `python check_faces.py` to print the results. The script reads the STL meshes in their original print coordinates, verifies the two passages at Z = 1.50 mm, then sections the pads at Z = 3.20 mm on the axes (0, ±12.5) mm. A negative clearance denotes radial overlap in that section. The nut circle is a lower bound for sharp full-height flats at any clocking. A positive result alone does not prove corner clearance.

These are nominal, centred two-dimensional sections. Actual chamfers, lateral shift, driver access, threads, tolerances and clamping remain unchecked. Verify the real seating footprint on a spare M disk and review bearing support before ordering the stack hardware. Keep the stack unloaded. No printed disk has been altered by this check.
