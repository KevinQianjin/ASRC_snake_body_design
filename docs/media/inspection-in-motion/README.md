# Inspection in Motion · Original edition

**[Latest film · Reach the Unreachable](reach-the-unreachable/README.md)** · [Watch online](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/film.html)

The [two-minute mission film](fixed-mount-19/README.md) follows the 19-visit schedule. The original edition below preserves the earlier A3-023 study.

[Download the 90-second film in 1080p](ASRC_Cinematic_Promo_1080p.mp4?raw=true) · [Watch the 30-second trailer](ASRC_Promo_30s.mp4?raw=true) · [Open the interactive handover](https://asrc-500g-design-handover.kevinqjchen.chatgpt.site/)

The film follows the 500 g U4+M2 robot from the six-module assembly to a simulated inspection of fastener A3-023. Select English or Traditional Chinese subtitles in either full-length version.

[![Film frames showing the six modules, tendon forces, probe approach and inspection results](ASRC_Frame_Guide.jpg)](ASRC_Cinematic_Promo_1080p.mp4?raw=true)

## Downloads

| File | Use | Size |
| --- | --- | ---: |
| [Full film, 1080p](ASRC_Cinematic_Promo_1080p.mp4?raw=true) | 90 seconds with English narration and two subtitle tracks | 44.4 MB |
| [Full film, 4K](ASRC_Cinematic_Promo_4K.mp4?raw=true) | 3840 × 2160 at 30 fps for projection | 459.9 MB |
| [Trailer](ASRC_Promo_30s.mp4?raw=true) | 30 seconds with English captions on screen | 17.6 MB |
| [Website loop](ASRC_Website_Hero.mp4?raw=true) | 15 seconds, silent, with space for a title on the left | 5.7 MB |
| [Blender project and sources](ASRC_Animation_Project.zip?raw=true) | Editable timelines, 3D studies, audio, frame data and rendering code | 137.6 MB |
| [4K poster](ASRC_Poster.png?raw=true) · [Frame guide](ASRC_Frame_Guide.jpg?raw=true) | Artwork and twelve time-coded stills | 2.5 MB combined |
| [English](ASRC_Promo_EN.srt?raw=true) · [Traditional Chinese](ASRC_Promo_TC.srt?raw=true) | Standalone subtitles for the 90-second film | 1.4 kB each |

Use the individual links above for the 4K film and Blender archive. Git LFS stores these two files. A source ZIP may contain only their pointers. In a clone with Git LFS installed, run `git lfs pull --include="docs/media/inspection-in-motion/*"` from the repository root. [SHA-256 checksums](SHA256SUMS) cover all nine downloads.

Extract the entire project archive before opening `studio/ASRC_Edit.blend` in Blender 4.3.2. Keep the adjacent `edit` folder in place. Open `studio/ASRC_Studies.blend` for the steering, inspection and U1 joint scenes. The included `studio/README.md` explains how to rebuild the native 4K frames.

## Reading the simulation

- **00:32–00:47** shows the [fixed-winch reference cycle](../../../README.md#full-motion-cycle-and-rope-tensions). The 12 forces follow the displayed step. At step 814 the highlighted B-up tendon carries 17.35 N.
- **00:47–01:06** compresses a 54.28-second [source-panel simulation](../../../simulations/u4m2/lanes_20261113/wing_three_port_20261202/README.md) into 19 seconds. The simulation clock includes a 10-second heating and imaging interval. The body follows the saved centreline with reconstructed internal roll. The probe is an envelope and the heat effect is illustrative.
- **01:06–01:17** shows the [best recorded result per fastener](../../../simulations/u4m2/lanes_20261113/wing_three_port_20261202/results/target_port_status.csv) across three openings. Of 168 targets, 90 have individual simulated round trips, six have loaded holds only and 72 have local imaging poses only. Installed-wing access and physical inspection performance remain unverified.
- **01:17–01:22** shows the U1 mechanical joint. See the [separate Leaf 02 animation](../../../cad/lanes_u4m2/u_leaf_mechanical_joint/recessed_backstop/media/ASRC_U1_Leaf02_Assembly_TC_EN.mp4?raw=true) for the full assembly sequence.
