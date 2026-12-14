# AK-47 / AKM Mechanical Assembly — Procedural Blender 5.2 Study

A fully procedural **Blender 5.2 LTS** Python project animating a 23-part AK-47 / AKM mechanical assembly, fire-mode switching (`SAFE` → `ОД` → `АВ`), iron-sight POV, supersonic bullet-time, and 38-cell 3D Voronoi watermelon ballistic disintegration — **built from pure Python with zero external 3D meshes or image textures**.

The complete rendered sequence runs **540 frames / 18.00 seconds at 30 FPS (1920×1080)** across **17 timeline-bound cameras**, paired with a frame-synchronized, voice-free stereo foley soundtrack.

![AK-47 / AKM Completed Armory Showcase](screenshots/hero_armory_finale.png)

> **Note:** This is a cinematic visual prop and an art-directed procedural animation. It is not engineering CAD, a manufacturing model, or a validated ballistic simulation.

---

## Screenshots

### Act I — Part-by-Part Mechanical Assembly

| 23-Part Exploded Blueprint | Open-Receiver FCG Internals & Markings |
| :---: | :---: |
| ![Exploded Assembly](screenshots/01_exploded_assembly.png) | ![Receiver & FCG Internals](screenshots/02_receiver_fcg_internals.png) |

| Barrel, Laminated Birch Handguards & Gas System | Bolt Carrier, Recoil Spring & Hinged Dust Cover |
| :---: | :---: |
| ![Barrel & Handguards Assembly](screenshots/03_barrel_handguards_assembly.png) | ![Bolt, Stock & Dust Cover Assembly](screenshots/04_bolt_stock_dustcover.png) |

| 30-Round Magazine Rock-and-Lock | First-Person Iron-Sight ADS POV |
| :---: | :---: |
| ![Magazine Rock-and-Lock](screenshots/05_magazine_rock_and_lock.png) | ![Iron-Sight ADS POV](screenshots/06_iron_sight_ads.png) |

### Acts II & III — Firing, 3D Voronoi Breakup & Cyclic Burst

| Slant-Brake Muzzle Ignition & Sparks | Bullet Entry & Hydrostatic 3D Voronoi Cracks |
| :---: | :---: |
| ![Muzzle Flash & Projectile](screenshots/07_muzzle_flash_ignition.png) | ![Voronoi Entry Fracture](screenshots/08_voronoi_entry_fracture.png) |

| 38-Cell 3D Voronoi Watermelon Disintegration | Settled Shards & Feathered Juice Puddles |
| :---: | :---: |
| ![Watermelon Explosion](screenshots/09_watermelon_explosion.png) | ![Settled Aftermath](screenshots/10_settled_aftermath.png) |

| Full-Auto Cyclic Burst & Ejecting Brass | Completed Armory Showcase & Cutaway Round |
| :---: | :---: |
| ![Full-Auto Burst](screenshots/11_full_auto_burst.png) | ![Armory Finale](screenshots/hero_armory_finale.png) |

### Full 16-Keyframe Storyboard (0s → 18s)

![16-Frame Sequence Storyboard](screenshots/storyboard_16_frames.png)

---

## Technical Highlights

- **100% Procedural Modeling (`scene_rifle.py`):** 23 articulated assembly roots organized into dedicated Blender collections — cold-hammer-forged barrel, 45° slant compensator with 720° thread-on spin, gas block & fluted gas tube, front/rear sight blocks, stamped steel receiver with dimples/rivets/3 FCG axis pins, Cyrillic selector markings (`SAFE`, `АВ`, `ОД`), rotating 2-lug bolt head & long-stroke piston carrier, helical recoil spring, hammer/trigger/disconnector internals, laminated birch stock & handguards, checkered Bakelite grip, curved 30-round magazine, and a foreground 180° cutaway `7.62×39mm` cartridge display.
- **Procedural Node Shaders & Pure Additive VFX (`ak47_masterpiece.py`):** Blender 5.2 `BLENDER_EEVEE` (`AgX`) with a dual-ray studio HDRI world (`ShaderNodeLightPath`), micro-crystalline parkerized receiver, satin hot-blued steel, mirror hard-chrome piston, multi-octave amber-shellac birch wood grain, additive muzzle plasma/sparks, Schlieren Mach cone, and parabolic ejecting brass casings.
- **38-Cell Domain-Warped 3D Voronoi Fracture (`scene_watermelon.py`):** Bijective 3D domain warp with an 8-step fixed-point inverse turns flat Voronoi bisections into organic curved botanical cracks across 38 watertight chunks (entry splinters, exit shards, rind slabs, core heart, and base husk), paired with 90 pulp morsels, 150 seeds, 280 velocity-aligned liquid streaks, feathered puddles, a gravitational static-equilibrium resting solver, and non-overlapping tabletop relaxation.
- **17-Camera Multi-Act Timeline:** Timeline-marker-bound camera choreography covering exploded assembly, FCG macro, barrel/furniture dolly, magazine lock, selector clicks, iron-sight ADS, sear release, muzzle flash, supersonic bullet-time tracking, slow-motion entry/explosion, cyclic burst recoil, and the armory finale.
- **Synchronized Voice-Free Foley Audio (`encode_ak47_video_with_audio.py`):** 18-second, 44.1 kHz, 16-bit stereo mix built from verified **CC0 1.0** physical object recordings (`audio_assets/`) combined with physically inspired room air, boundary-layer airflow, and pressure-impulse synthesis — mastered to `-19 LUFS` with 83 frame-aligned events documented in [`audio_sources.md`](audio_sources.md) and [`audio_events.json`](audio_events.json).

---

## Repository Structure

```text
.
├── ak47_masterpiece.blend            # Ready-to-open Blender 5.2 scene (self-contained, packed audio & scripts)
├── ak47_masterpiece.py               # Scene setup, procedural shaders, lighting, 17 cameras, VFX & render CLI
├── scene_rifle.py                    # Procedural AK-47 / AKM rifle prop & 23-part assembly animation
├── scene_watermelon.py               # Procedural 38-cell 3D Voronoi watermelon fracture & ballistic physics
├── encode_ak47_video_with_audio.py   # Synchronized CC0 foley mixer, LUFS mastering & FFmpeg H.264/AAC encoder
├── finalize_render.py                # Post-render repair frames & 16 hero stills helper
├── verify_project.py                 # Automated Blender scene QA & geometry integrity check
├── ak47_soundscape.wav               # 18-second synchronized stereo foley master (44.1 kHz, 16-bit)
├── audio_assets/                     # CC0 1.0 source recording excerpts & sources.json provenance
├── audio_sources.md                  # Recording provenance, CC0 credits & sound-design notes
├── audio_events.json                 # Frame-aligned sound event manifest (83 events)
├── audio_quality.json                # Measured loudness & peak verification metrics
├── project_quality.json              # Scene integrity & watertight fracture cell QA report
├── prompt.txt                        # Full project specification prompt
├── screenshots/                      # Curated Full-HD hero renders & 16-frame storyboard
├── .gitignore
├── LICENSE
└── README.md
```

---

## Requirements & Usage

### Requirements
- **Blender 5.2+ LTS** (tested with Blender 5.2.2 LTS)
- **Python 3** with `numpy` and `scipy` (for rebuilding the soundtrack)
- **FFmpeg** on `PATH` (for audio mastering and final H.264/AAC MP4 muxing)

### Open Directly in Blender
Open `ak47_masterpiece.blend` in Blender 5.2+ to inspect all 23 articulated rifle assemblies, 38 fracture cells, procedural shader graphs, and scrub all 540 animated frames interactively.

### Build & Render from Command Line

```bash
# On macOS, set BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
BLENDER="blender"

# 1. Rebuild the complete procedural scene and save ak47_masterpiece.blend
"$BLENDER" --background --python ak47_masterpiece.py -- --mode build_only

# 2. Render all 16 Full-HD (1920x1080) hero stills into renders/
"$BLENDER" --background --python ak47_masterpiece.py -- --mode stages --res-x 1920 --res-y 1080 --samples 48

# 3. Render a fast inspection preview of key frames into previews/
"$BLENDER" --background --python ak47_masterpiece.py -- --mode preview --res-x 960 --res-y 540 --samples 16 --preview-frames 104,244,275,338,353,526

# 4. Render all 540 Full-HD animation frames into frames/ (supports --start-frame / --end-frame resuming)
"$BLENDER" --background --python ak47_masterpiece.py -- --mode anim --res-x 1920 --res-y 1080 --samples 40 --start-frame 1 --end-frame 540
```

### Rebuild Audio & Encode MP4

```bash
# Set up Python audio dependencies
python3 -m venv .audio-venv
.audio-venv/bin/python -m pip install numpy scipy

# Rebuild the 18-second stereo WAV master and event/quality manifests
.audio-venv/bin/python encode_ak47_video_with_audio.py --audio-only

# Mux all 540 rendered PNG frames + ak47_soundscape.wav into ak47_masterpiece.mp4 (H.264 CRF 16 + AAC 192k)
.audio-venv/bin/python encode_ak47_video_with_audio.py --mux-only
```

### Finalize & Verify QA

```bash
# Optional: re-render frames 271-279 + 16 hero stills on an existing .blend without rebuilding geometry
"$BLENDER" --background ak47_masterpiece.blend --python finalize_render.py

# Run read-only scene integrity checks (cameras, 23 assembly roots, 38 closed fracture cells, packed audio)
"$BLENDER" --background ak47_masterpiece.blend --python verify_project.py
```

---

## Audio Attribution & License

- Project source code and documentation are released under the [MIT License](LICENSE).
- External audio excerpts in `audio_assets/` are licensed under [Creative Commons CC0 1.0 (Public Domain)](https://creativecommons.org/publicdomain/zero/1.0/); full source links and creator credits are listed in [`audio_sources.md`](audio_sources.md) and [`audio_assets/sources.json`](audio_assets/sources.json).
