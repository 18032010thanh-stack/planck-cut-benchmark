"""Collect one complete GitHub environment run and make its reviewable film.

Only native outputs and licensed source are packaged. Reference media is never
read, downloaded or included. A completed assembly remains a review candidate.
"""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class ArtifactRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if target.scheme != 'https':
            raise ValueError('Artifact redirects must remain HTTPS')
        redirected = super().redirect_request(req, fp, code, msg, headers, newurl)
        if target.netloc != urllib.parse.urlsplit(req.full_url).netloc:
            redirected.remove_header('Authorization')
        return redirected


OPENER = urllib.request.build_opener(ArtifactRedirect())


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def api(path, destination=None):
    url = 'https://api.github.com/repos/' + os.environ['GITHUB_REPOSITORY'] + path
    request = urllib.request.Request(url, headers={
        'Authorization': 'Bearer ' + os.environ['GH_TOKEN'],
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'uphill-native-assembly',
    })
    for attempt in range(4):
        try:
            with OPENER.open(request, timeout=90) as response:
                if destination is None:
                    return json.load(response)
                with Path(destination).open('wb') as target:
                    shutil.copyfileobj(response, target)
            return destination
        except (urllib.error.URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def extract_artifact(row, destination, zip_sha256=None):
    if row.get('expired'):
        raise ValueError('Artifact expired: ' + str(row['id']))
    expected = zip_sha256 or row.get('digest', '').removeprefix('sha256:')
    if len(expected) != 64:
        raise ValueError('Artifact must have a SHA-256 digest')
    destination.mkdir(parents=True, exist_ok=True)
    archive = destination.parent / (str(row['id']) + '.zip')
    api('/actions/artifacts/' + str(row['id']) + '/zip', archive)
    if sha(archive) != expected:
        raise ValueError('Artifact ZIP digest mismatch: ' + str(row['id']))
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError('Artifact ZIP CRC failed')
        names=set()
        for member in z.infolist():
            rel = PurePosixPath(member.filename)
            if rel.is_absolute() or '..' in rel.parts or '\\' in member.filename:
                raise ValueError('Unsafe ZIP member')
            if member.filename in names:
                raise ValueError('Duplicate artifact ZIP member')
            names.add(member.filename)
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('ZIP symlinks are not accepted')
        z.extractall(destination)
    archive.unlink()
    return {'artifact_id': row['id'], 'artifact_name': row['name'],
            'zip_sha256': expected, 'size_in_bytes': row.get('size_in_bytes')}


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise RuntimeError('This collector is for GitHub Actions')
    from uphill.finish import assemble
    request = json.loads((ROOT / 'uphill/request.json').read_text())
    if request['stage'] != 'production' or request['authorized'] is not True:
        raise ValueError('Assembly requires the authorized full production request')
    run_id = int(os.environ['GITHUB_RUN_ID'])
    attempt = int(os.environ['GITHUB_RUN_ATTEMPT'])
    source_commit = os.environ['GITHUB_SHA']
    rows = []
    page = 1
    while True:
        data = api(f'/actions/runs/{run_id}/artifacts?per_page=100&page={page}')
        rows.extend(data['artifacts'])
        if len(rows) >= data['total_count']:
            break
        page += 1
    expected = {f'uphill-{run_id}-{j["id"]}-{attempt}': j for j in request['jobs']}
    selected = {}
    for row in rows:
        if row['name'] in expected:
            if row['name'] in selected:
                raise ValueError('Duplicate worker artifact: ' + row['name'])
            if row['workflow_run']['head_sha'] != source_commit:
                raise ValueError('Artifact belongs to another source revision')
            selected[row['name']] = row
    if set(selected) != set(expected):
        raise ValueError('Missing worker artifacts: ' + repr(sorted(set(expected) - set(selected))))
    work = ROOT / 'uphill-assembly-inputs'
    output = ROOT / 'uphill-final'
    work.mkdir(exist_ok=True)
    output.mkdir(exist_ok=True)
    def hydrate(item):
        name,row=item
        folder = work / expected[name]['id']
        evidence=extract_artifact(row, folder)
        reports = list(folder.rglob('receipt.json'))
        if len(reports) != 1:
            raise ValueError('Expected exactly one worker receipt')
        report = json.loads(reports[0].read_text())
        if (report['source_commit'] != source_commit or int(report['run_id']) != run_id
                or report['request_id'] != request['id']
                or report['job']['id'] != expected[name]['id']
                or sorted(f['frame'] for f in report['frames']) != sorted(expected[name]['frames'])):
            raise ValueError('Worker receipt identity/coverage mismatch')
        return evidence
    with ThreadPoolExecutor(max_workers=4) as pool:
        provenance=list(pool.map(hydrate,sorted(selected.items())))
    audio = request.get('audio_artifact', {
        'id': 16727563315,
        'zip_sha256': '134777f0379a3f87436340469090cc579a4f1e508a9f29d5a85d244663222263',
        'mix_sha256': 'f175601761d181c6555d79a7ae739d6163926a0c0adadad7b1faa678baf4883c',
    })
    audio_meta = api('/actions/artifacts/' + str(audio['id']))
    audio_evidence = extract_artifact(audio_meta, work / 'audio', audio['zip_sha256'])
    mixes = list((work / 'audio').rglob('mix.wav'))
    if len(mixes) != 1 or sha(mixes[0]) != audio['mix_sha256']:
        raise ValueError('Selected audio master identity mismatch')
    video = assemble(work, output / 'UPHILL_ENVIRONMENT_REVIEW.mp4', mixes[0])
    probe = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', str(video)], text=True))
    stream = next(x for x in probe['streams'] if x['codec_type'] == 'video')
    if (int(stream['nb_read_frames']) != 454 or stream['r_frame_rate'] != '24/1'
            or (stream['width'], stream['height']) != (1080, 1920)):
        raise ValueError('Encoded film does not match the 454-frame picture contract')
    archives = list(work.rglob('UPHILL_ENVIRONMENT_CANDIDATE.blend'))
    if len(archives) != 1:
        raise ValueError('Expected one packed native environment scene')
    scene = archives[0]
    owner = json.loads((scene.parent / 'receipt.json').read_text())
    if sha(scene) != owner['scene']['sha256']:
        raise ValueError('Packed environment scene identity mismatch')
    interaction = scene.parent / 'INTERACTION_TIMELINE.json'
    interaction_evidence = owner.get('interaction_timeline', {})
    if (interaction_evidence.get('file') != interaction.name
            or interaction_evidence.get('frames') != 454
            or not interaction.is_file()
            or sha(interaction) != interaction_evidence.get('sha256')):
        raise ValueError('Baked interaction timeline identity or coverage mismatch')
    manifest = {
        'schema': 'uphill.environment-master-candidate/v1', 'status': 'PENDING_ACTUAL_FILM_REVIEW',
        'source_commit': source_commit, 'run_id': run_id, 'request_id': request['id'],
        'actor_free': True, 'reference_pixels_included': False,
        'frames': 454, 'fps': 24, 'resolution': [1080, 1920],
        'scene_sha256': sha(scene), 'video_sha256': sha(video),
        'interaction_timeline': interaction_evidence,
        'audio_sha256': sha(mixes[0]), 'audio_auditioned': False,
        'render_artifacts': provenance, 'audio_artifact': audio_evidence,
    }
    manifest_path = output / 'ENVIRONMENT_CANDIDATE.json'
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    (output / 'ENCODED_STREAMS.json').write_text(json.dumps(probe, indent=2) + '\n')
    bundle = output / 'UPHILL_ENVIRONMENT_CANDIDATE_SOURCE.zip'
    with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(scene, 'UPHILL_ENVIRONMENT_CANDIDATE.blend')
        z.write(interaction, interaction.name)
        z.write(manifest_path, manifest_path.name)
        for folder in ('uphill', 'fonts'):
            for source in sorted((ROOT / folder).iterdir()):
                if source.is_file() and source.suffix in {'.py', '.json', '.mjs', '.txt', '.md', '.ttf'}:
                    z.write(source, source.relative_to(ROOT).as_posix())
    print(json.dumps({'video': video.name, 'video_sha256': sha(video),
                      'source_bundle': bundle.name, 'source_zip_sha256': sha(bundle),
                      'status': manifest['status']}), flush=True)


if __name__ == '__main__':
    main()
