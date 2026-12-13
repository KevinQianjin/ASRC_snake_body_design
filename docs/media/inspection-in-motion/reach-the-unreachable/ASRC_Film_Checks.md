# Reach the Unreachable · Production checks

## Picture and sound

| Edition | Raster | Frames | Playback |
| --- | --- | --- | --- |
| [UHD](ASRC_Cinematic_Promo_4K.mp4?raw=true) | 3840 × 2160 | 3,600 | 60 s at 60 fps |
| [Presentation](ASRC_Cinematic_Promo_1080p.mp4?raw=true) | 1920 × 1080 | 3,600 | 60 s at 60 fps |
| [Landscape trailer](ASRC_Promo_30s.mp4?raw=true) | 1920 × 1080 | 900 | 30 s at 30 fps |
| [Portrait trailer](ASRC_Promo_Vertical.mp4?raw=true) | 1080 × 1920 | 900 | 30 s at 30 fps |
| [Silent product loop](ASRC_Website_Hero.mp4?raw=true) | 1920 × 1080 | 288 | 12 s at 24 fps |

All five files decoded through the end in FFmpeg. The video timestamps span a continuous frame grid with the MP4 index ahead of the media. The master uses 1920 × 1080 and 2240 × 1260 CAD renders, resampled and composited with native UHD typography. The portrait camera was rendered separately. The [frame guide](ASRC_Frame_Guide.jpg) uses decoded presentation frames.

The four narrated cuts include 48 kHz stereo AAC and selectable English subtitles. Extracted cues matched the timed SRT files. Matching editions have identical AAC payload hashes. FFmpeg's EBU R128 filter measured −14.6 LUFS integrated for the 60-second film and −14.4 LUFS for the 30-second cut. Both true peaks measured −2.1 dBTP. The English voice is synthesized with Kokoro. The score and effects are generated in the project.

The website uses a 1,800-frame 1280 × 720 encode with external WebVTT. Its desktop, tablet and portrait product loops each contain 288 frames. All four web files passed full decoding. The loop returns to the same generated pose and camera at 12 seconds. The last frame of each file precedes that repeat by one frame.

## What the camera shows

The [source study](../../../../simulations/u4m2/lanes_20261113/wing_stationary_20261212/README.md) found 168 modeled acquisition opportunities for the 500 g head. The six supplied mission files were compared byte for byte with the study at [1fdd748](https://github.com/KevinQianjin/ASRC_snake_body_design/commit/1fdd74853507fcdefb3e38318a788f027d3b796d).

- The insertion and turn illustrate visit 15. Commands 637 and 656 correspond to A2-035 and A1-036. The display interpolates saved body poses and compresses dwell time.
- The wide shot uses the [ordered completion times](../../../../simulations/u4m2/lanes_20261113/wing_stationary_20261212/results/axial/captures.csv). Each of the 168 unique identifiers first lights on its own frame. The first is A2-054 at frame 2,314. The last is A1-052 at frame 2,594. Frames are zero-based. The production archive contains the full mapping in `studio/edit/Capture_frames.csv`.
- The clock includes 19 visits and 18 transfers outside the tank. The calculated 2,719.946 seconds round to 45 min 20 sec on screen. Each simulated capture has a 10-second imaging interval.
- The probe is a display envelope. Light effects show capture locations. The study provides no thermal pixels, defect classifications, installed-wing access tests or physical reliability measurements.

## Editable package

The [ZIP](ASRC_Animation_Project.zip?raw=true) contains a Blender 4.3.2 editing project, the visit 15 motion study, rendering sources, CAD and mission inputs, speech takes and separate music, voice and final mixes. After extraction to a new directory, the checksum manifest verified and Blender rendered a sample frame from each edit. The three sequences have 19, 21 and 21 contiguous picture clips with relative media paths. The visit study reopened with 43 objects and 20 shape-key data blocks. Recompiling the bundled renderer reproduced 26 sampled images from the production sources.

[Return to the film](README.md)
