#!/usr/bin/env python3
"""Original frame-accurate, voice-free foley mix and 18 second H.264 encoder.

Run `.audio-venv/bin/python encode_ak47_video_with_audio.py --audio-only`
then `.audio-venv/bin/python encode_ak47_video_with_audio.py --mux-only`.
All downloaded recordings are CC0; see audio_sources.md.  No speech, music,
existing project code, or downloaded 3D assets are used.
"""
from __future__ import annotations
import argparse
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, resample_poly

ROOT = Path(__file__).resolve().parent
SR = 44100
FPS = 30
DURATION = 18.0
N = int(SR * DURATION)
RNG = np.random.default_rng(1968)
FFMPEG = shutil.which('ffmpeg') or '/opt/homebrew/bin/ffmpeg'
EVENTS = []


def time_of(frame):
    return (float(frame) - 1) / FPS


def normalize(a, peak=1.0):
    a = np.asarray(a, dtype=np.float64)
    m = np.max(np.abs(a), initial=0.0)
    return a * peak / max(m, 1e-10)


def fade(a, attack=.001, release=.018):
    a = a.copy()
    na = min(int(SR * attack), len(a))
    nr = min(int(SR * release), len(a))
    if na:
        a[:na] *= np.linspace(0, 1, na) ** .5
    if nr:
        a[-nr:] *= np.linspace(1, 0, nr) ** 1.5
    return a


def filt(a, cutoff, kind='lowpass', order=3):
    return sosfilt(butter(order, cutoff, kind, fs=SR, output='sos'), a)


def pitch(a, ratio):
    # Band-limited resampling gives a natural varispeed performance variation.
    return resample_poly(a, 1000, max(1, round(1000 * ratio)))


def read_asset(key):
    p = ROOT / 'audio_assets' / f'{key}.mp3'
    if not p.is_file():
        raise FileNotFoundError(f'Missing CC0 recording: {p}')
    raw = subprocess.check_output([FFMPEG, '-v', 'error', '-i', str(p),
                                   '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'])
    a = np.frombuffer(raw, '<f4').astype(np.float64)
    return a - np.mean(a)


def segment(a, start, length, rate=1.0, peak=1):
    s = a[int(start*SR):int((start+length)*SR)]
    if rate != 1:
        s = pitch(s, rate)
    if len(s):
        window=max(1,round(.001*SR))
        energy=np.convolve(np.abs(s),np.ones(window)/window,mode='same')
        onset=np.flatnonzero(energy > max(np.max(energy)*.08,1e-8))
        if len(onset):
            s=s[max(0,int(onset[0])-round(.001*SR)):]
    return fade(normalize(s, peak))


class Mixer:
    def __init__(self):
        self.dry = np.zeros((N, 2), dtype=np.float64)

    def add(self, sound, when, gain=1, pan=0, label=None, source=None):
        a = np.asarray(sound)
        index = int(round(when * SR))
        if index < 0:
            a = a[-index:]
            index = 0
        a = a[:max(0, N-index)]
        if not len(a):
            return
        p = np.asarray(pan)
        if p.ndim == 0:
            theta = (float(p)+1) * math.pi / 4
            l, r = math.cos(theta), math.sin(theta)
        else:
            p = p[:len(a)]
            l, r = np.cos((p+1)*math.pi/4), np.sin((p+1)*math.pi/4)
        self.dry[index:index+len(a), 0] += a * gain * l
        self.dry[index:index+len(a), 1] += a * gain * r
        if label:
            EVENTS.append(dict(name=label, time=round(when, 6),
                               frame=round(when*FPS+1, 3), source=source))

    def finish(self):
        # Small studio: three short, diffuse early reflections, no huge tails.
        a = self.dry.copy()
        for delay, gain, cross in [(.033, .073, True), (.067, .047, False),
                                   (.118, .026, True)]:
            n = round(delay * SR)
            tap = self.dry[:-n, ::-1] if cross else self.dry[:-n]
            a[n:] += gain * tap
        a[:,0] = filt(a[:,0], 30, 'highpass', 2)
        a[:,1] = filt(a[:,1], 30, 'highpass', 2)
        # Transparent soft knee, identical envelope in both stereo channels.
        level = np.max(np.abs(a), axis=1)
        knee = .72
        compressed = np.where(level <= knee, level,
                              knee + .24 * np.tanh((level-knee)/.24))
        a *= (compressed / np.maximum(level, 1e-12))[:,None]
        peak = np.max(np.abs(a))
        if peak > .95:
            a *= .95/peak
        edge = int(.05*SR)
        a[:edge] *= np.linspace(0, 1, edge)[:,None]
        a[-int(.20*SR):] *= np.linspace(1, 0, int(.20*SR))[:,None]
        return a


def modal_ping(length=.38, base=2400, decay=.045):
    # Quiet reinforcement only; real recorded shell transients remain dominant.
    t = np.arange(round(SR*length))/SR
    a = np.zeros(len(t))
    for harmonic, strength in [(1,1), (1.477,.42), (2.111,.22), (2.61,.13)]:
        a += strength*np.sin(2*np.pi*base*harmonic*t)*np.exp(-t/(decay/harmonic))
    return normalize(fade(a, .0003, .02))


def pressure_impulse():
    t = np.arange(round(SR*.72))/SR
    freq = 26 + 69*np.exp(-t*8)
    phase = 2*np.pi*np.cumsum(freq)/SR
    return np.sin(phase)*np.exp(-t*6)*(1-np.exp(-t*100))


def boundary_layer():
    # Turbulence passing the camera: sweep the band and pan with the projectile.
    length=1.24
    count=round(SR*length)
    t=np.arange(count)/SR
    noise=RNG.standard_normal(count)
    low=filt(noise, [250, 1200], 'bandpass')
    high=filt(noise, [1300, 6500], 'bandpass')
    f=t/length
    env=np.sin(np.pi*f)**1.3
    sig=(low*(1-f)+high*f)*env
    return normalize(sig), np.linspace(-.8, .7, count)


def create_soundscape():
    mix=Mixer()
    A={k:read_asset(k) for k in ['ak47','splash','splash_small','metal_click',
                                 'melon','wood','reload','casings']}
    # At -61 dBFS, filtered air is felt as a quiet room, without a synthetic drone.
    air=filt(RNG.standard_normal(N), [70, 850], 'bandpass')
    mix.add(normalize(air), 0, .0012, -.25, 'Quiet non-vocal studio air', 'physical synthesis')
    click=segment(A['metal_click'], .065, .38)
    wood=segment(A['wood'], .29, .48)
    catch=segment(A['reload'], .53, .26)
    slide=segment(A['reload'], 1.48, .40)
    casing=segment(A['casings'], .78, .53)
    # Every visible seating event gets a short, object-dependent impact.
    # Pans follow the exploded component field across the first five cameras.
    assembly=[
      (14,.18,-.18,.83,'Receiver seating'),(26,.12,-.12,1.13,'Trigger guard lock'),
      (44,.09,.10,1.22,'Trigger pivot seating'),(50,.105,.05,.91,'Hammer seating'),
      (57,.060,.22,1.42,'Hammer spring seating'),(60,.115,.25,.97,'Rear sight block seating'),
      (74,.23,.22,.65,'Barrel press-fit'),(82,.12,.30,.91,'Lower handguard seating'),
      (86,.115,.34,.96,'Gas block seating'),(93,.10,.40,1.15,'Gas tube snap'),
      (96,.095,.42,1.07,'Upper handguard seating'),(99,.12,.45,.87,'Front sight seating'),
      (104,.065,.54,1.48,'Cleaning rod metallic ring'),(107,.12,.45,.91,'Muzzle brake stop'),
      (122,.19,-.58,.74,'Buttstock seating'),(127,.14,-.35,.83,'Grip ferrule lock'),
      (136,.095,-.04,1.13,'Bolt head seating'),(141,.135,-.08,.99,'Carrier enters rails'),
      (146,.060,-.2,1.46,'Recoil spring tang'),(151,.23,-.14,.72,'Dust cover latch slam'),
      (155,.09,-.1,1.12,'Selector plate seating'),(169,.13,-.07,.98,'Magazine front lug'),
      (178,.22,.04,.82,'Magazine rear catch lock')]
    for frame,gain,pan,rate,label in assembly:
        mix.add(pitch(click,rate), time_of(frame), gain,pan,label,'metal_click')
        if frame in [82,96,122,127]:
            mix.add(pitch(wood,rate),time_of(frame)+.006,gain*.72,pan,
                    label+' wood body resonance','wood')
        if frame in [136,141,169,178]:
            mix.add(pitch(catch,rate),time_of(frame),gain*.6,pan,source='reload')
        if frame in [57,146]:
            mix.add(modal_ping(length=.22,base=3600 if frame==57 else 4200,decay=.023),
                    time_of(frame),.015,pan,label+' delicate wire ring','physical synthesis')
    for f in [198,414,514]:
        mix.add(pitch(click,1.25 if f==414 else 1.09),time_of(f),.25,-.08,
                'Safety selector detent','metal_click')
        mix.add(segment(A['casings'],2.91,.18,1.16),time_of(f)+.009,.08,-.08,source='casings')
    mix.add(pitch(slide,.94),time_of(209),.23,-.18,'Carrier drawn rearward','reload')
    mix.add(pitch(catch,.84),time_of(220),.29,-.18,'Carrier spring-driven lockup','reload')
    mix.add(pitch(click,1.4),time_of(264),.13,-.1,'Sear release and hammer strike','metal_click')
    # Select only isolated gun report transients and their decay, no surrounding speech.
    shot_starts=[1.210,2.612,3.642,4.650,5.343]
    shot_frames=[271,432,444,466,478]
    for i,(f,s) in enumerate(zip(shot_frames,shot_starts)):
        shot=segment(A['ak47'],s,.55,rate=[1,.98,1.02,.99,1.01][i])
        mix.add(shot,time_of(f),.91,-.20 if i<3 else -.47,
                f'AK-47 report {i+1}','ak47')
        # Immediate bolt clatter stays attached to the muzzle report.
        mix.add(pitch(catch,1.25),time_of(f)+.036,.15,-.18,source='reload')
        mix.add(pitch(click,1.5),time_of(f)+.085,.085,-.15,source='metal_click')
        # Real brass recordings, then a light high metal resonance on bench contact.
        contact_delay=(2.65+math.sqrt(2.65**2+4*4.9*2.47))/9.8 + 1/FPS
        bounce_interval=math.pi/24  # Matches abs(sin(u*24)) in the casing animation.
        for j,gain in enumerate([.11,.065,.027]):
            delay=contact_delay+j*bounce_interval
            mix.add(pitch(casing,1.18+j*.14),time_of(f)+delay,gain,-.5,
                    f'Brass casing {i+1} bench bounce {j+1}','casings')
            mix.add(modal_ping(base=2400+i*110+j*190),time_of(f)+delay,.014/(j+1),-.5,
                    source='physical synthesis')
        if i:
            mix.add(segment(A['melon'],[2.445,3.390,6.55,7.84][i-1],.28,rate=1.04),
                    time_of(f)+.065,.19,.62,f'Downrange wet hit {i}','melon')
            mix.add(segment(A['splash_small'],.013,.40,rate=1.08),
                    time_of(f)+.071,.12,.62,source='splash_small')
    whoosh,pan=boundary_layer()
    mix.add(whoosh,time_of(296),.11,pan,'Bullet boundary-layer Doppler pass','physical synthesis')
    # Actual cantaloupe crush recordings provide plant-fibre rupture, not human foley.
    mix.add(segment(A['melon'],1.325,.36,rate=.84),time_of(334),.39,.20,
            'Fruit entry rind rupture','melon')
    mix.add(segment(A['splash_small'],.012,.50,rate=.83),time_of(335),.26,.13,
            'Backwards entry liquid jet','splash_small')
    mix.add(pressure_impulse(),time_of(345),.28,.35,
            'Hydrostatic cavity pressure impulse','physical synthesis')
    mix.add(segment(A['melon'],8.90,.57,rate=.70),time_of(345),.44,.40,
            'Fruit catastrophic rupture','melon')
    mix.add(segment(A['splash'],.24,1.46,rate=.80),time_of(347),.27,.47,
            'Broad expanding liquid splash','splash')
    mix.add(segment(A['splash_small'],.012,.48,rate=.68),time_of(351),.22,.64,
            'Exit spray liquid','splash_small')
    # Individually staggered chunks and pith landings, with lighter juice tails.
    for i,f in enumerate([371,374,377,379,381,383,386,389,392,396]):
        pan=-.42+i*.095
        start=[2.445,3.39,5.24,6.55,7.84,10.25][i%6]
        gain=[.19,.16,.21,.14,.17,.13,.11,.09,.075,.045][i]
        mix.add(segment(A['melon'],start,.24,rate=.95+i*.035),time_of(f),gain,pan,
                f'Wet rind chunk landing {i+1}','melon')
        mix.add(pitch(wood,1.0+i*.031),time_of(f)+.007,gain*.3,pan,source='wood')
        mix.add(segment(A['splash_small'],.016,.32,rate=1.05+i*.05),time_of(f)+.02,
                gain*.42,pan,source='splash_small')
    for i,t in enumerate([13.22,13.37,13.61,16.17,16.45,16.71]):
        mix.add(segment(A['splash'],1.66+(i%3)*.08,.15,rate=1.45),t,.025,.4,
                'Small juice droplet','splash')
    a=mix.finish()
    path=ROOT/'ak47_soundscape.wav'
    pcm=np.rint(np.clip(a,-1,1)*32767).astype('<i2')
    with wave.open(str(path),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes(pcm.tobytes())
    (ROOT/'audio_events.json').write_text(json.dumps(EVENTS,indent=2)+'\n')
    # Film foley is dynamic; master to an audible -19 LUFS with a true-peak cap.
    # The first measurement drives the second render; output remains exactly 18 s.
    measure=subprocess.run([FFMPEG,'-hide_banner','-nostats','-i',str(path),
        '-af','loudnorm=I=-19:TP=-1.8:LRA=11:print_format=json','-f','null','-'],
        capture_output=True,text=True,check=True)
    stats=json.loads(re.search(r'\{[^{}]+\}',measure.stderr,re.S).group(0))
    filtered=ROOT/'audio_assets'/'mastering_tmp.wav'
    norm=(f"loudnorm=I=-19:TP=-1.8:LRA=11:measured_I={stats['input_i']}:"
          f"measured_TP={stats['input_tp']}:measured_LRA={stats['input_lra']}:"
          f"measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}:"
          "linear=false:print_format=json")
    mastered=subprocess.run([FFMPEG,'-v','info','-nostats','-y','-i',str(path),
        '-af',norm,'-ar',str(SR),'-ac','2','-t','18','-c:a','pcm_s16le',str(filtered)],
        capture_output=True,text=True,check=True)
    filtered.replace(path)
    with wave.open(str(path),'rb') as w:
        a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape(-1,2)/32768
    verify=subprocess.run([FFMPEG,'-hide_banner','-nostats','-i',str(path),
        '-af','loudnorm=I=-19:TP=-1.8:LRA=11:print_format=json','-f','null','-'],
        capture_output=True,text=True,check=True)
    mastering=json.loads(re.search(r'\{[^{}]+\}',verify.stderr,re.S).group(0))
    report=dict(duration_seconds=len(a)/SR,sample_rate=SR,channels=2,bits=16,
                peak_dbfs=float(20*np.log10(np.max(np.abs(a)))),
                rms_dbfs=float(20*np.log10(np.sqrt(np.mean(a*a)))),
                integrated_lufs=float(mastering['input_i']),
                true_peak_dbfs=float(mastering['input_tp']),
                events=len(EVENTS),voices=False,music=False)
    (ROOT/'audio_quality.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'wav':str(path),**report},indent=2))
    return path


def mux(args):
    wav=ROOT/'ak47_soundscape.wav'
    if not wav.exists():
        raise FileNotFoundError(wav)
    frames=ROOT/args.frames
    missing=[f for f in range(1,541) if not (frames/f'frame_{f:04d}.png').is_file()]
    if missing:
        raise RuntimeError(f'{len(missing)} animation frames missing; first: {missing[:12]}')
    output=ROOT/args.output
    command=[FFMPEG,'-y','-hide_banner','-framerate','30','-start_number','1',
             '-i',str(frames/'frame_%04d.png'),'-i',str(wav),'-map','0:v:0',
             '-map','1:a:0','-frames:v','540','-t','18','-c:v','libx264',
             '-pix_fmt','yuv420p','-crf','16','-preset',args.preset,
             '-c:a','aac','-b:a','192k','-ar','44100','-ac','2',
             '-movflags','+faststart','-metadata','title=AKM | Mechanical study',
             '-metadata','comment=Original procedural scene; CC0 field-recorded foley and original physical sound design.',
             str(output)]
    subprocess.run(command,check=True)
    print(f'Encoded {output}')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio-only',action='store_true')
    parser.add_argument('--mux-only',action='store_true')
    parser.add_argument('--frames',default='frames')
    parser.add_argument('--output',default='ak47_masterpiece.mp4')
    parser.add_argument('--preset',default='slow')
    args=parser.parse_args()
    if not args.mux_only:
        create_soundscape()
    if not args.audio_only:
        mux(args)


if __name__=='__main__':
    main()
