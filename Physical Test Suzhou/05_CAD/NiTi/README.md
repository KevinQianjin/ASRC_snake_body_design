# NiTi spring geometry

These four STEP files describe the shaped metal leaves in one U module in the original assembly frame. Each U module uses one set, giving 16 installed strips. Keep one extra Leaf 02 for the separate PL03 coupon. The M rods are separate straight stock, one Ø1.80 × 96 mm rod per M module.

For module coordinates rotate the source about X by +90°, then about Z by −45° at the origin. The STEP files retain their source coordinates.

| ID | Module X, Y signs | File |
|---|---|---|
| 01 | +, − | [Leaf 01](U_leaf_spring_01.step) |
| 02 | +, + | [Leaf 02](U_leaf_spring_02.step) |
| 03 | −, − | [Leaf 03](U_leaf_spring_03.step) |
| 04 | −, + | [Leaf 04](U_leaf_spring_04.step) |

Exported from solids 2–5 of [the source U assembly](https://github.com/KevinQianjin/ASRC_snake_body_design/blob/e2958920cf932c1bb19d943811151b6300e4ca56/cad/modules/UniDirectional_96.step). The older individual exports contained truncated records. Each new STEP file passed reimport, a single-solid check and a bidirectional Boolean volume comparison to its original. See [source hash, solid IDs and results](../../06_Validation/step_check.json).

Keep the original shaped ends and inward curve. No holes are required in the leaves. Nominal free length is 94 mm. These geometry references do not define a stock substitution, heat treatment, finish, allowable stress or tolerances. Verify the actual parts before assembly. Do not print the spring profiles as polymer substitutes.
