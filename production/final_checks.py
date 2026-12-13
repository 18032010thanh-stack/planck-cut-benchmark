"""Technical Dream House delivery checks; this module does not perform auditory QA.

Decode the actual encoded video, inspect every presentation timestamp, verify the
599 frame ledger and decoded lossless RGB bytes, and distinguish AAC priming/padding from audible
track duration. Successful checks mean TECHNICAL_PASS only. Visual, motion and
listening reviews remain separate evidence owned by the production coordinator.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import wave

import numpy as np

FRAMES = 599
FPS = 24
SIZE = (1080, 1920)
RATE = 48000
SAMPLES = FRAMES * (RATE // FPS)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def safe_file(root, relative):
    require(isinstance(relative, str) and relative and not Path(relative).is_absolute()
            and '..' not in Path(relative).parts, 'Unsafe result-relative path')
    path = root / relative
    require(path.resolve().is_relative_to(root.resolve()) and path.is_file()
            and not path.is_symlink(), 'Missing or unsafe result file: ' + relative)
    return path


def read_pcm16(path):
    with wave.open(str(path), 'rb') as stream:
        require(stream.getcomptype() == 'NONE' and stream.getsampwidth() == 2,
                'Audio source must be uncompressed PCM16 WAV')
        require(stream.getframerate() == RATE and stream.getnchannels() == 2,
                'Audio source must be 48 kHz stereo')
        samples = stream.getnframes()
        data = np.frombuffer(stream.readframes(samples), dtype='<i2').reshape(-1, 2)
    require(len(data) == samples, 'Truncated PCM data')
    return data


def pcm_metrics(data):
    array = data.astype(np.float64)
    if np.issubdtype(data.dtype, np.integer):
        array /= 32768.0
    peak = float(np.max(np.abs(array))) if array.size else 0.0
    rms = float(np.sqrt(np.mean(array * array))) if array.size else 0.0
    return dict(samples_per_channel=len(array), channels=2, sample_peak=peak,
                sample_peak_dbfs=20 * math.log10(max(peak, 1e-15)),
                rms_dbfs=20 * math.log10(max(rms, 1e-15)),
                clipped_sample_count=int(np.count_nonzero(np.abs(array) >= 32767 / 32768)),
                auditory_review='NOT_PERFORMED')


def run_json(argv):
    process = subprocess.run(argv, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(not process.stderr.strip(), 'Decoder reported errors: ' + process.stderr.decode(errors='replace')[:1000])
    return json.loads(process.stdout)


def inspect_encoded_video(path):
    ffprobe = shutil.which('ffprobe')
    require(ffprobe, 'ffprobe must be installed in the GitHub finishing runner')
    info = run_json([ffprobe, '-v', 'error', '-select_streams', 'v:0',
                     '-show_streams', '-show_frames', '-show_entries',
                     'stream=codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,time_base,start_pts,duration_ts,nb_frames:'
                     'frame=best_effort_timestamp,pkt_duration,duration', '-of', 'json', str(path)])
    require(len(info.get('streams', [])) == 1, 'Expected exactly one selected video stream')
    stream = info['streams'][0]
    require(stream['codec_name'] == 'h264', 'Delivery video must be H.264')
    require((stream['width'], stream['height']) == SIZE, 'Encoded video dimensions differ')
    require(stream['pix_fmt'] == 'yuv420p', 'Encoded video is not yuv420p')
    require(Fraction(stream['avg_frame_rate']) == FPS, 'Encoded average FPS differs')
    base = Fraction(stream['time_base'])
    decoded = info.get('frames', [])
    require(len(decoded) == FRAMES, f'Actual decoded video frame count is {len(decoded)}, expected {FRAMES}')
    for number, frame in enumerate(decoded):
        require(Fraction(int(frame['best_effort_timestamp'])) * base == Fraction(number, FPS),
                f'Video PTS gap, duplicate or offset at frame {number + 1}')
    require(int(stream.get('start_pts', 0)) == 0, 'Video starts at a nonzero PTS')
    duration = int(stream['duration_ts']) * base
    require(duration == Fraction(FRAMES, FPS), 'Video duration does not equal 599 / 24')
    return dict(codec=stream['codec_name'], decoded_frames=len(decoded), fps=FPS,
                time_base=str(base), duration_fraction=str(duration),
                duration_seconds=float(duration), first_frame_seconds=0,
                last_frame_seconds=float(Fraction(FRAMES - 1, FPS)),
                contiguous_presentation_timestamps=True)


def inspect_encoded_audio(path, reference_pcm):
    ffprobe, ffmpeg = shutil.which('ffprobe'), shutil.which('ffmpeg')
    require(ffprobe and ffmpeg, 'ffprobe and ffmpeg are required')
    info = run_json([ffprobe, '-v', 'error', '-select_streams', 'a:0',
                     '-show_streams', '-show_packets', '-show_entries',
                     'stream=codec_name,sample_rate,channels,time_base,start_pts,duration_ts:'
                     'packet=pts,duration,side_data_list', '-of', 'json', str(path)])
    require(len(info.get('streams', [])) == 1, 'Expected an AAC audio stream')
    stream = info['streams'][0]
    require(stream['codec_name'] == 'aac' and int(stream['sample_rate']) == RATE
            and stream['channels'] == 2, 'Delivery audio must be AAC, 48 kHz, stereo')
    base = Fraction(stream['time_base'])
    duration_samples = int(stream['duration_ts']) * base * RATE
    require(duration_samples == SAMPLES,
            f'Audible AAC duration is {duration_samples} samples, expected {SAMPLES}; do not hide this with -shortest')
    require(int(stream.get('start_pts', 0)) == 0, 'Audio starts at a nonzero presentation time')
    packets = info.get('packets', [])
    require(packets, 'No encoded audio packets')
    for previous, current in zip(packets, packets[1:]):
        require(int(current['pts']) == int(previous['pts']) + int(previous['duration']),
                'Audio packet timestamp discontinuity')
    skip = sum(int(side.get('skip_samples', 0)) for packet in packets
               for side in packet.get('side_data_list', []))
    discard = sum(int(side.get('discard_padding', 0)) for packet in packets
                  for side in packet.get('side_data_list', []))
    first_pts = int(packets[0]['pts']) * base * RATE
    require(skip == max(0, -first_pts), 'AAC priming skip does not match negative packet PTS')
    process = subprocess.run([ffmpeg, '-v', 'error', '-i', str(path), '-map', '0:a:0',
                              '-f', 'f32le', '-acodec', 'pcm_f32le', '-'], check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    require(not process.stderr.strip(), 'Audio decode reported errors')
    require(len(process.stdout) % 8 == 0, 'Truncated decoded stereo float samples')
    decoded = np.frombuffer(process.stdout, dtype='<f4').reshape(-1, 2)
    padding = len(decoded) - SAMPLES
    require(0 <= padding < 1024, f'Unexpected AAC decoded sample count/padding: {padding}')
    # This metric checks that muxing used the intended mix. It is not a listening score.
    a = reference_pcm[::16].astype(np.float64).reshape(-1) / 32768
    b = decoded[:SAMPLES:16].astype(np.float64).reshape(-1)
    denominator = float(np.sqrt(np.dot(a, a) * np.dot(b, b)))
    similarity = float(np.dot(a, b) / denominator) if denominator else 0.0
    require(denominator > 0 and similarity > .90, 'Encoded audio does not track the intended WAV at zero delay')
    return dict(codec='aac', sample_rate=RATE, channels=2, expected_samples=SAMPLES,
                audible_duration_samples=int(duration_samples), duration_fraction=str(Fraction(SAMPLES, RATE)),
                encoded_packets=len(packets), first_packet_pts_samples=int(first_pts),
                priming_skip_samples=skip, signaled_discard_padding_samples=discard,
                decoded_samples=len(decoded), decoder_padding_samples=padding,
                zero_delay_reference_correlation=similarity,
                decoded_metrics=pcm_metrics(decoded[:SAMPLES]), auditory_review='NOT_PERFORMED')


def inspect_lossless_chunk(root, chunk):
    """Decode every FFV1 frame without resizing, dropping, duplicating or limiting it.

    The hash is of top-to-bottom RGB24 pixels, matching Pillow's RGB image.tobytes()
    in the native Blender finishing worker. FFV1's bgr0 storage changes channel
    order only. A compressed file hash alone cannot establish decoded coverage.
    """
    path = safe_file(root, chunk['path'])
    require(sha(path) == chunk['sha256'], 'Lossless chunk file hash mismatch')
    rows = chunk['frames']
    require([row['frame'] for row in rows] == list(range(chunk['start'], chunk['end'] + 1)),
            'Lossless chunk ledger is incomplete or unordered')
    info = run_json(['ffprobe', '-v', 'error', '-show_streams', '-show_entries',
                     'stream=codec_type,codec_name,width,height,pix_fmt', '-of', 'json', str(path)])
    streams = info.get('streams', [])
    require(len(streams) == 1 and streams[0]['codec_type'] == 'video'
            and streams[0]['codec_name'] == 'ffv1', 'A finish chunk must contain one lossless FFV1 stream')
    require((streams[0]['width'], streams[0]['height']) == SIZE
            and streams[0]['pix_fmt'] == 'bgr0', 'Lossless chunk dimensions/pixel format differ')
    size = SIZE[0] * SIZE[1] * 3
    count = 0
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(['ffmpeg', '-v', 'error', '-xerror', '-threads', '1', '-i', str(path),
                                    '-map', '0:v:0', '-an', '-fps_mode', 'passthrough',
                                    '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'],
                                   stdout=subprocess.PIPE, stderr=errors)
        try:
            while True:
                data = bytearray()
                while len(data) < size:
                    block = process.stdout.read(size - len(data))
                    if not block:
                        break
                    data.extend(block)
                if not data:
                    break
                require(len(data) == size, 'Truncated RGB frame in lossless chunk')
                require(count < len(rows), 'Lossless chunk has undeclared extra frames')
                require(hashlib.sha256(data).hexdigest() == rows[count]['rgb_sha256'],
                        f'Lossless RGB mismatch at output F{rows[count]["frame"]:04d}')
                count += 1
            require(process.wait(timeout=60) == 0, 'Lossless decoder failed')
            errors.seek(0)
            require(not errors.read().strip(), 'Lossless decoder reported corrupt data')
        except BaseException:
            if process.poll() is None:
                process.kill()
            process.wait()
            raise
        finally:
            process.stdout.close()
    require(count == len(rows), 'Lossless chunk is missing decoded frames')
    return dict(start=chunk['start'], end=chunk['end'], decoded_frames=count,
                artifact_id=chunk['artifact_id'], sha256=chunk['sha256'],
                lossless_rgb_hashes_match=True)


def audit(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    root = manifest_path.parent
    manifest = json.loads(manifest_path.read_text())
    require(manifest['schema'] == 'dream-house.finish-result/v1', 'Unsupported finish ledger')
    require(manifest['fps'] == FPS and manifest['frame_count'] == FRAMES
            and tuple(manifest['size']) == SIZE, 'Wrong delivery timeline contract')
    rows = manifest['frames']
    require([r['frame'] for r in rows] == list(range(1, FRAMES + 1)), 'Missing, duplicate or unordered frame ledger position')
    chunks = manifest['chunks']
    require(chunks and [row for chunk in chunks for row in chunk['frames']] == rows,
            'Lossless chunk frame ledgers do not match final timeline ledger')
    require(len({chunk['artifact_id'] for chunk in chunks}) == len(chunks), 'Duplicate selected chunk artifact')
    with ThreadPoolExecutor(max_workers=2) as pool:
        lossless = list(pool.map(lambda chunk: inspect_lossless_chunk(root, chunk), chunks))
    require(sum(chunk['decoded_frames'] for chunk in lossless) == FRAMES, 'Decoded lossless coverage is not 599 frames')
    audio_path = safe_file(root, manifest['audio']['path'])
    require(sha(audio_path) == manifest['audio']['sha256'], 'Master WAV hash mismatch')
    pcm = read_pcm16(audio_path)
    require(len(pcm) == SAMPLES, 'Master WAV sample count must be exactly 1,198,000')
    metrics = pcm_metrics(pcm)
    require(metrics['sample_peak'] > 1e-6, 'Master WAV is silent')
    require(metrics['clipped_sample_count'] == 0, 'Master WAV has clipped PCM samples')
    movie = safe_file(root, manifest['video']['path'])
    require(sha(movie) == manifest['video']['sha256'], 'Movie file hash mismatch')
    with ThreadPoolExecutor(max_workers=2) as pool:
        video_future = pool.submit(inspect_encoded_video, movie)
        audio_future = pool.submit(inspect_encoded_audio, movie, pcm)
        video, audio = video_future.result(), audio_future.result()
    return dict(schema='dream-house.final-technical-checks/v1', status='TECHNICAL_PASS',
                manifest_sha256=sha(manifest_path), verified_lossless_rgb_frames=FRAMES,
                lossless_chunks=lossless,
                video=video, master_pcm=metrics, encoded_audio=audio,
                visual_review='NOT_PERFORMED', motion_review='NOT_PERFORMED',
                auditory_review='NOT_PERFORMED', similarity_score=None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        result = audit(args.manifest)
        code = 0
    except (ValueError, TypeError, KeyError, IndexError, OSError, wave.Error, subprocess.SubprocessError) as error:
        result = dict(status='TECHNICAL_FAIL', error=f'{type(error).__name__}: {error}',
                      visual_review='NOT_PERFORMED', auditory_review='NOT_PERFORMED')
        code = 2
    Path(args.output).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'error') if k in result}))
    raise SystemExit(code)


if __name__ == '__main__':
    main()
