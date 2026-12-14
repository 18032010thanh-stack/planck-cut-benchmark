"""GitHub CPU audio: adapted visible-subtitle TTS and original synthesized Foley.

Reuses the project's voice.py Kokoro ONNX path and stage/audio5.py stem approach.
No reference audio, sampled effects, paid service, or custom voice clone is used.
"""
import hashlib
import importlib.metadata
import json
from math import gcd, pi
import os
from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parents[1]
SR, FPS, FRAMES, N = 48000, 24, 454, 908000
TAU = 2 * pi
RNG = np.random.default_rng(241214)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')


def fade(x, attack=.006, release=.018):
    x = np.asarray(x, dtype=np.float64).copy()
    for length, end in [(min(int(attack*SR), len(x)//2), False),
                        (min(int(release*SR), len(x)//2), True)]:
        ramp = np.linspace(0, 1, max(length, 1))
        if length:
            if end:
                x[-length:] *= ramp[::-1]
            else:
                x[:length] *= ramp
    return x


def band_noise(n, lo, hi):
    x = sosfilt(butter(3, [lo, hi], btype='bandpass', fs=SR, output='sos'), RNG.standard_normal(n))
    return x / max(np.sqrt(np.mean(x*x)), 1e-9)


def layer(stem, start, signal, gain=1., pan=0.):
    first = round(start*SR)
    size = min(len(signal), N-first)
    if first < 0 or size <= 0:
        raise ValueError('Sound event outside picture')
    gains = np.sqrt([(1-pan)/2, (1+pan)/2])
    stem[first:first+size] += np.asarray(signal[:size])[:, None] * gains * gain


def original_sfx():
    """Designed action cues; timing is visual adaptation, not source-audio transcription."""
    engine, effects = np.zeros((N, 2)), np.zeros((N, 2))
    t = np.arange(N)/SR
    anchors = [0, 1.04, 1.3, 1.95, 2.33, 3.45, 13.2, 15.2, 15.75, 16.2, 16.375, 16.65, 17.3, 18.917]
    rpm = np.interp(t, anchors, [1650, 2100, 1450, 1900, 1300, 780, 810, 1400, 2300, 3800, 5400, 6200, 850, 800])
    rpm *= 1 + .008*np.sin(TAU*3.3*t) + .003*np.sin(TAU*11.2*t)
    phase = TAU*np.cumsum(rpm/30)/SR  # Four-cylinder four-stroke firing cadence.
    motor = sum(a*np.sin(k*phase + .13*k) for k, a in enumerate([.8, .48, .29, .19, .12, .07], 1))
    motor = np.tanh(motor) * (1 + .05*np.sin(phase/2))
    gain = np.interp(t, [0, 2.4, 3.5, 15.3, 16.2, 16.5, 17.3, 18.917], [.075, .065, .032, .035, .085, .17, .012, .012])
    layer(engine, 0, fade(motor*gain, .03, .07), pan=-.12)
    # Tire contact only while approaching the stop; stationary sections remain quiet.
    roll = fade(band_noise(int(3.45*SR), 130, 850), .04, .48)
    layer(engine, 0, roll, .008, .08)
    events = []
    for frame in (34, 49, 55, 374):
        q = np.arange(int(.12*SR))/SR
        click = (.7*np.sin(TAU*185*q) + .3*np.sin(TAU*540*q))*np.exp(-q*48)
        click += band_noise(len(q), 600, 3600)*np.exp(-q*80)*.12
        layer(effects, (frame-1)/FPS, fade(click, .001, .02), .105, .16)
        events.append(dict(kind='original gear/pedal clunk', frame=frame, duration=.12))
    q = np.arange(int(.38*SR))/SR
    brake = np.sin(TAU*(1280*q-460*q*q))*(.65+.2*np.sin(TAU*24*q))
    brake += band_noise(len(q), 800, 4200)*.12
    layer(effects, 74/FPS, fade(brake, .035, .18), .075)
    events.append(dict(kind='original short brake squeak', frame=75, duration=.38))
    for frame, duration, pan in [(208, .19, .35), (274, .28, -.38)]:
        q = np.arange(int(duration*SR))/SR
        horn = np.sin(TAU*420*q)+.7*np.sin(TAU*505*q)+.14*np.sin(TAU*1260*q)
        layer(effects, (frame-1)/FPS, fade(horn, .012, .035), .085, pan)
        events.append(dict(kind='original dual-tone traffic horn', frame=frame, duration=duration))
    q = np.arange(int(.45*SR))/SR
    impact = np.sin(TAU*(44*q + (125-44)*.07*(1-np.exp(-q/.07))))*np.exp(-q*8)
    impact += .18*band_noise(len(q), 500, 6500)*np.exp(-q*28)
    layer(effects, 393/FPS, fade(impact, .001, .08), .37)
    q = np.arange(int(.95*SR))/SR
    rush = band_noise(len(q), 90, 1600)*np.exp(-q*4.2)*(1+.25*np.sin(TAU*17*q))
    layer(effects, 396/FPS, fade(rush, .025, .14), .047, -.16)
    events.append(dict(kind='original launch impact and air rush', frame=394, duration=1.075))
    return engine, effects, events


def fit_speech(samples, sample_rate, target):
    g = gcd(SR, sample_rate)
    x = resample_poly(np.asarray(samples).reshape(-1), SR//g, sample_rate//g)
    active = np.flatnonzero(np.abs(x) > max(.003, np.max(np.abs(x))*.012))
    if not len(active):
        raise ValueError('TTS returned no active speech')
    x = x[max(0, active[0]-480):min(len(x), active[-1]+961)]
    factor = max(1., len(x)/(target-1920))
    if factor > 2.3:
        raise ValueError(f'Utterance needs excessive timing compression: {factor:.3f}x')
    if factor > 1.01:
        chain = f'atempo={factor:.8f}' if factor <= 2 else f'atempo=2,atempo={factor/2:.8f}'
        command = [imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error',
                   '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', 'pipe:0',
                   '-af', chain, '-f', 'f32le', 'pipe:1']
        result = subprocess.run(command, input=x.astype('<f4').tobytes(), capture_output=True, check=True)
        x = np.frombuffer(result.stdout, dtype='<f4').astype(float)
    if len(x) > target:
        raise ValueError('Time-stretched speech exceeds its subtitle window; no speech was cut')
    gain = min(.19/max(np.sqrt(np.mean(x*x)), 1e-9), .72/max(np.max(np.abs(x)), 1e-9))
    return fade(x*gain), factor


def write_wav(path, values):
    if not np.isfinite(values).all() or np.max(np.abs(values)) >= 1:
        raise ValueError(f'Nonfinite or clipped signal: {path}')
    wavfile.write(path, SR, np.rint(values*32767).astype(np.int16))


def metrics(values):
    rms = np.sqrt(np.mean(values.reshape(FRAMES, SR//FPS, 2)**2, axis=(1, 2)))
    return dict(samples=len(values), channels=2, peak_dbfs=round(float(20*np.log10(max(np.max(np.abs(values)), 1e-12))), 3),
                rms_dbfs=round(float(20*np.log10(max(np.sqrt(np.mean(values*values)), 1e-12))), 3),
                clipping_samples=int(np.sum(np.abs(values) >= .999)),
                frames_above_minus60_dbfs=int(np.sum(rms > .001)),
                frame_rms_dbfs=np.round(20*np.log10(np.maximum(rms, 1e-12)), 2).tolist())


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('Audio generation is authorized on GitHub Actions only')
    request_path = ROOT/'uphill/audio_request.json'
    request = json.loads(request_path.read_text())
    if request['schema'] != 'uphill.adapted-audio/v1' or request['authorized'] is not True:
        raise ValueError('Unexpected audio request')
    if (request['sample_rate'], request['frame_count'], request['fps']) != (SR, FRAMES, FPS):
        raise ValueError('Unexpected audio timeline')
    out, cache = ROOT/'uphill-audio-output', ROOT/'uphill-audio-models'
    out.mkdir(exist_ok=True)
    cache.mkdir(exist_ok=True)
    (out/'lines').mkdir(exist_ok=True)
    report = dict(schema='uphill.adapted-audio-result/v1', request_id=request['id'],
                  source_commit=os.environ['GITHUB_SHA'], run_id=os.environ['GITHUB_RUN_ID'],
                  request_sha256=sha(request_path), sample_rate=SR, samples=N, duration_seconds=N/SR,
                  source_audio_used=False, custom_voice_clone=False, auditory_review='NOT_PERFORMED',
                  reference_audio_auditioned=False, purpose='subtitle-derived adaptation', lines=[])
    try:
        from kokoro_onnx import Kokoro
        for filename in ('kokoro-v1.0.onnx', 'voices-v1.0.bin'):
            path = cache/filename
            if not path.exists():
                subprocess.run(['curl', '--fail', '--location', '--retry', '3', '--max-time', '180',
                                request['model_base_url']+filename, '-o', str(path)], check=True)
        model = Kokoro(str(cache/'kokoro-v1.0.onnx'), str(cache/'voices-v1.0.bin'))
        report['models'] = {p.name: sha(p) for p in cache.iterdir() if p.is_file()}
        speech = np.zeros((N, 2))
        cues = json.loads((ROOT/'uphill/audio_cues.json').read_text())['cues']
        for cue in cues:
            role = request['cue_roles'][cue['id']]
            config = request['voices'][role]
            line = next(v for v in cue['lines'] if v['language'] == config['language'])
            item = dict(id=cue['id'], text=line['text'], language=line['language'], voice=config['preset'],
                        start_frame=cue['start_frame'], end_frame=cue['end_frame'])
            try:
                text = line['text']
                if config['language'] == 'ja':
                    from misaki import ja
                    text, _ = ja.JAG2P()(text)
                samples, rate = model.create(text, voice=config['preset'], speed=1.08,
                                             lang=config['phoneme_language'], is_phonemes=config['language']=='ja')
                budget = (cue['end_frame']-cue['start_frame']+1)*(SR//FPS)
                fitted, tempo = fit_speech(samples, rate, budget)
                write_wav(out/'lines'/f'{cue["id"]}.wav', fitted)
                layer(speech, (cue['start_frame']-1)/FPS, fitted, pan=config['pan'])
                item.update(status='SYNTHESIZED', samples=len(fitted), tempo_factor=round(tempo, 5),
                            sha256=sha(out/'lines'/f'{cue["id"]}.wav'))
            except Exception as exc:
                if config['language'] != 'ja' or not request['japanese_optional']:
                    raise
                item.update(status='OMITTED_JAPANESE_DEPENDENCY_OR_SYNTHESIS_ERROR', error=repr(exc))
            report['lines'].append(item)
        engine, effects, events = original_sfx()
        active = np.max(np.abs(speech).reshape(FRAMES, SR//FPS, 2), axis=(1, 2)) > .015
        duck = np.repeat(1-.65*gaussian_filter1d(active.astype(float), .8), SR//FPS)[:, None]
        mix = speech + (engine+effects)*duck
        scale = min(1., 10**(-1/20)/max(np.max(np.abs(mix)), 1e-9))
        mix *= scale
        mix[-1920:] *= np.linspace(1, 0, 1920)[:, None]
        report['sfx_events'], report['master_gain'] = events, scale
        report['outputs'] = {}
        for name, stem in [('dialogue', speech), ('engine', engine), ('sfx', effects), ('mix', mix)]:
            path = out/f'{name}.wav'
            write_wav(path, stem)
            report['outputs'][name] = dict(file=path.name, sha256=sha(path), **metrics(stem))
        report['versions'] = {p: importlib.metadata.version(p) for p in ('kokoro-onnx', 'onnxruntime', 'misaki', 'numpy', 'scipy')}
        report['implementation'] = {n: sha(ROOT/'uphill'/n) for n in ('audio.py', 'audio_cues.json', 'audio_requirements.txt')}
        report['technical_status'] = 'COMPLETE' if all(x['status']=='SYNTHESIZED' for x in report['lines']) else 'COMPLETE_WITH_JAPANESE_OMITTED'
        save_json(out/'credits.json', request['credits'])
    except Exception as exc:
        report.update(technical_status='FAILED', error=repr(exc))
        raise
    finally:
        save_json(out/'audio_manifest.json', report)
    print(json.dumps({k: report[k] for k in ('technical_status', 'samples', 'duration_seconds', 'auditory_review')}))


if __name__ == '__main__':
    main()
