"""Private QA comparison: frame-aligned original and actual finished V2.

Reference pixels appear only in the explicitly labelled comparison, never in
production. This is a postproduction QA utility; it does not render Blender.
"""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
import sys
import tempfile


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def probe(path):
    return json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams',
        '-show_format', '-of', 'json', str(path)], text=True))


def picture_contract(path):
    data = probe(path)
    video = next(s for s in data['streams'] if s['codec_type'] == 'video')
    if (video['width'], video['height'], video['avg_frame_rate'],
            int(video['nb_read_frames'])) != (1080, 1920, '24/1', 599):
        raise ValueError('Comparison input is not native1080x1920/24FPS/599: ' + str(path))
    frames = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_frames',
        '-show_entries', 'frame=best_effort_timestamp_time', '-of', 'json',
        str(path)], text=True))['frames']
    timestamps = [float(f['best_effort_timestamp_time']) for f in frames]
    if len(timestamps) != 599 or any(abs(t-i/24) > 0.000002 for i, t in enumerate(timestamps)):
        raise ValueError('Input pictures are not exactly zero-based24FPS')
    return {'sha256': sha(path), 'width': 1080, 'height': 1920, 'frames': 599,
            'fps': 24, 'first_pts_seconds': timestamps[0],
            'last_pts_seconds': timestamps[-1], 'all_picture_pts_verified': True}


def packet_hash(path):
    return subprocess.check_output([
        'ffmpeg', '-v', 'error', '-i', str(path), '-map', '0:a:0',
        '-c:a', 'copy', '-f', 'hash', '-hash', 'sha256', '-'], text=True).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = picture_contract(args.reference)
    identity = json.loads((Path(__file__).resolve().parents[2] / "shared/source_identity.json").read_text())
    if source["sha256"] != identity["source_sha256"]:
        raise ValueError("Comparison reference differs from the reviewed original")
    rendered = picture_contract(args.candidate)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    font = Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    if not font.is_file():
        raise FileNotFoundError(font)
    # Each image remains1080x1920; the80px title strip is outside the picture.
    graph = (
        '[0:v]trim=start_frame=0:end_frame=599,setpts=N/(24*TB),'
        'format=yuv420p,pad=iw:ih+80:0:80:black,'
        f"drawtext=fontfile={font}:text='REFERENCE / ORIGINAL':fontsize=32:fontcolor=white:x=30:y=24[left];"
        '[1:v]trim=start_frame=0:end_frame=599,setpts=N/(24*TB),'
        'format=yuv420p,pad=iw:ih+80:0:80:black,'
        f"drawtext=fontfile={font}:text='DREAM HOUSE V2 / R03':fontsize=32:fontcolor=white:x=30:y=24[right];"
        '[left][right]hstack=inputs=2:shortest=1[out]')
    with tempfile.TemporaryDirectory(prefix='dreamhouse_compare_', dir=args.output.parent) as tmp:
        silent = Path(tmp) / 'comparison_picture.mp4'
        subprocess.run([
            'ffmpeg', '-y', '-v', 'warning', '-i', str(args.reference),
            '-i', str(args.candidate), '-filter_complex', graph, '-map', '[out]',
            '-an', '-frames:v', '599', '-c:v', 'libx264', '-preset', 'medium',
            '-crf', '17', '-pix_fmt', 'yuv420p', '-r', '24', '-threads', '4',
            '-movflags', '+faststart', str(silent)], check=True)
        # Separate mux preserves the full AAC tail; never duplicate both inputs' audio.
        subprocess.run([
            'ffmpeg', '-y', '-v', 'warning', '-i', str(silent), '-i', str(args.candidate),
            '-map', '0:v:0', '-map', '1:a:0', '-c', 'copy', '-movflags', '+faststart',
            str(args.output)], check=True)
    result = probe(args.output)
    video = next(s for s in result['streams'] if s['codec_type'] == 'video')
    if (video['width'], video['height'], video['avg_frame_rate'],
            int(video['nb_read_frames'])) != (2160, 2000, '24/1', 599):
        raise ValueError('Comparison output contract failed')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(args.output), '-f', 'null', '-'], check=True)
    original_audio, candidate_audio, comparison_audio = map(packet_hash,
        (args.reference, args.candidate, args.output))
    if not original_audio == candidate_audio == comparison_audio:
        raise ValueError('Comparison soundtrack must match both original and candidate AAC payload')
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'shared'))
    from finish_video import verify_audio_timing
    audio_timing = verify_audio_timing(str(args.reference), str(args.output))
    receipt = {
        'purpose': 'PRIVATE_LABELLED_SOURCE_VS_RENDER_QA_NOT_PRODUCTION_ARTWORK',
        'reference': source, 'candidate': rendered,
        'output_sha256': sha(args.output), 'frames': 599, 'fps': 24,
        'output_size': [2160, 2000], 'picture_size_per_side': [1080, 1920],
        'frame_mapping': 'Both sides: imageF is source decoded indexF-1 at(F-1)/24seconds',
        'interpolation': False, 'audio_streams': 1,
        'audio_payload_hash': comparison_audio, 'original_audio_preserved': True,
        'audio_timing_verification': audio_timing,
        'visual_qa_status': 'PENDING_THREE_ROUNDS',
        'tool_sha256': sha(Path(__file__)), 'header_font_sha256': sha(font)}
    args.output.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'output': str(args.output.resolve()), 'sha256': receipt['output_sha256'],
                      'frames': 599, 'fps': 24}, indent=2))


if __name__ == '__main__':
    main()
