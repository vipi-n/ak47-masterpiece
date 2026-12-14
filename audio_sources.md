# Soundtrack sources and method

The 18-second `ak47_soundscape.wav` uses recordings of physical objects, edited and synchronized by the newly written `encode_ak47_video_with_audio.py`. No speech, vocal performances, or music are deliberately included. The source selections are isolated object transients, not full unedited field recordings.

All recordings used are **CC0 1.0 / public domain**, verified on their individual Freesound description pages on 15 November 2026. High-quality MP3 previews supplied by Freesound are preserved in `audio_assets/`. The script folds them to mono before positioning each sound in a stereo field. Audio source licensing is separate from the newly authored project code.

| Local key | Recording and creator | What it contributes |
|---|---|---|
| `ak47` | [AK-47 Firing — dwightsabeast](https://freesound.org/people/dwightsabeast/sounds/395572/) | Five isolated gun reports from a Tascam DR-05 recording |
| `metal_click` | [metal-click.wav — newagesoup](https://freesound.org/people/newagesoup/sounds/337865/) | Recorded metal lock/shed-door clack; pitched and layered for assembly, latch, selector, and sear transients. Original shed recording credited by source to EpicWizard |
| `reload` | [9mm pistol load and chamber — michorvath](https://freesound.org/people/michorvath/sounds/427593/) | Natural metal magazine/rack transients used as a foley equivalent; this is not an authenticated AK-specific rack recording |
| `casings` | [Clean Revolver Reload — Dredile](https://freesound.org/people/Dredile/sounds/177863/) | Recorded prop mechanism and real loose casings, edited into mechanical accents and brass contacts |
| `wood` | [Wood Impact — michorvath](https://freesound.org/people/michorvath/sounds/269717/) | Wood body resonance for furniture seating and impacts on the bench |
| `melon` | [Smash Torture Sound.wav — bdavis](https://freesound.org/people/bdavis/sounds/169139/) | **A real cantaloupe smashed with a hammer**, used as natural fruit-fibre rupture and wet chunk foley. The title describes a film sound effect; the recording method is fruit crushing, without vocal performance |
| `splash` | [Water Splash 1 — qubodup](https://freesound.org/people/qubodup/sounds/210428/) | Water poured/splashed onto soil and plants, recorded with a Zoom H2; edited into larger liquid spray and droplets |
| `splash_small` | [Water Splash — qubodup](https://freesound.org/people/qubodup/sounds/737234/) | Brief tap-water splash into a sink, recorded with a Zoom H2n; used for smaller wet jets and splats |

The source license is [Creative Commons CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). Sources are credited for provenance even though CC0 does not require attribution. Direct media URLs are in `audio_assets/sources.json`.

## Original sound design

Quiet filtered room air, the bullet's moving boundary-layer airflow, the short hydrostatic pressure impulse, and very quiet brass resonances are physically inspired synthesis written for this project. These are **not claimed to be field recordings**. Actual gun reports, impact transients, wet fruit tearing, wood, and water remain the primary audible layers.

Edits include isolated transient selection, gain, small varispeed variations, high/low-pass filtering, stereo placement, and three subtle studio reflections at 33/67/118 ms. No AI-generated speech, creature sounds, grunts, or music are used. The master targets -19 LUFS and a -1.4 dB true-peak ceiling. `audio_quality.json` records the rendered result, and `audio_events.json` lists frame-aligned events.

## Rebuild

```sh
.audio-venv/bin/python encode_ak47_video_with_audio.py --audio-only
.audio-venv/bin/python encode_ak47_video_with_audio.py --mux-only
```

The audio authoring environment uses NumPy and SciPy. Muxing uses FFmpeg with H.264 CRF 16, yuv420p, 30 fps, 540 frames, AAC 192 kbps stereo, and MP4 fast-start metadata. The clip and WAV are exactly 18 seconds long.

## Synchronization against the rendered scene

The final mix follows the implemented 23 assembly seating frames: 14, 26, 44, 50, 57, 60, 74, 82, 86, 93, 96, 99, 104, 107, 122, 127, 136, 141, 146, 151, 155, 169, and 178. Both handguards, the stock, and the grip include recorded wood resonance; the two spring seats have a quiet fine-wire ring. Quiet recording pre-roll is removed so an event's declared frame describes its audible attack.

Brass contacts follow the implemented parabolic trajectory rather than the earlier prompt's suggested short delay: first contact occurs **1.06348 seconds after each report**, including the animation's one-frame launch delay, followed by contacts at **1.19438** and **1.32528 seconds**. The bounce spacing is `pi/24` seconds, matching the damped sine used in the rendered casing animation. The completed mix contains **83 labeled events**; unlabelled secondary layers are included within these events.
