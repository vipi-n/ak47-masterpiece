"""Finish an already-built cinematic scene; never rebuilds or resets geometry.

Usage:
  Blender --background ak47_masterpiece.blend --python finalize_render.py
  Blender --background ak47_masterpiece.blend --python finalize_render.py -- --stills-only
  Blender --background ak47_masterpiece.blend --python finalize_render.py -- --repair-only
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import bpy

BASE = Path(__file__).resolve().parent
HERO_FRAMES = [10, 46, 104, 130, 171, 206, 244, 275, 316, 338, 353, 392, 418, 446, 480, 526]
EMBEDDED_SOURCES = [
    'ak47_masterpiece.py',
    'scene_rifle.py',
    'scene_watermelon.py',
    'encode_ak47_video_with_audio.py',
]


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--repair-only', action='store_true', help='Render frames 271–279 only.')
    modes.add_argument('--stills-only', action='store_true', help='Render the sixteen hero stills only.')
    cli = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    return parser.parse_args(cli)


def select_shot(scene, frame):
    """Use the camera bound to the last timeline marker before this frame."""
    scene.frame_set(frame)
    shots = [marker for marker in scene.timeline_markers if marker.camera is not None and marker.frame <= frame]
    if shots:
        scene.camera = max(shots, key=lambda marker: marker.frame).camera
    if scene.camera is None:
        raise RuntimeError(f'No camera is available for frame {frame}.')


def render(scene, frame, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    select_shot(scene, frame)
    scene.render.filepath = str(destination)
    print(f'FINALIZE_RENDERING {frame} {destination}', flush=True)
    bpy.ops.render.render(write_still=True)
    if not destination.is_file() or destination.stat().st_size == 0:
        raise RuntimeError(f'Render did not create a complete image: {destination}')


def restore_animation_defaults(scene):
    scene.eevee.taa_render_samples = 40
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.24
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.frame_start = 1
    scene.frame_end = 540
    scene.render.filepath = str(BASE / 'frames' / 'frame_')
    select_shot(scene, 526)


def main():
    args = arguments()
    scene = bpy.context.scene
    if not bpy.data.filepath:
        raise RuntimeError('Load the finished .blend before running this helper.')
    blend_path = Path(bpy.data.filepath).resolve()
    # Validate all embedding inputs before starting a potentially long render.
    sources = {name: (BASE / name).read_text(encoding='utf-8') for name in EMBEDDED_SOURCES}
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGB'
    scene.render.image_settings.color_depth = '8'
    scene.render.use_file_extension = True
    try:
        if not args.stills_only:
            scene.eevee.taa_render_samples = 40
            scene.render.use_motion_blur = True
            scene.render.motion_blur_shutter = 0.24
            for frame in range(271, 280):
                render(scene, frame, BASE / 'frames' / f'frame_{frame:04d}.png')
        if not args.repair_only:
            scene.eevee.taa_render_samples = 48
            scene.render.use_motion_blur = False
            manifest = []
            for number, frame in enumerate(HERO_FRAMES, start=1):
                name = f'render_{number:02d}.png'
                render(scene, frame, BASE / 'renders' / name)
                manifest.append({'name': name, 'frame': frame})
            (BASE / 'renders' / 'manifest.json').write_text(
                json.dumps({
                    'resolution': [1920, 1080],
                    'samples': 48,
                    'motion_blur': False,
                    'stills': manifest,
                }, indent=2) + '\n', encoding='utf-8')
    finally:
        restore_animation_defaults(scene)
    for name, content in sources.items():
        block = bpy.data.texts.get(name)
        if block is None:
            block = bpy.data.texts.new(name)
        else:
            block.clear()
        block.write(content)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
    print('FINALIZE_COMPLETE', flush=True)


if __name__ == '__main__':
    main()
