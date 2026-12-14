"""Build an exact finishing request from coordinator-selected, verified receipts.

This read-only coordinator utility neither renders nor chooses a latest artifact.
Selection JSON explicitly names collections, scenes, passes and frame positions.
It fails on duplicates, missing images, changed bytes or incomplete final coverage.
Visual acceptance is a separate review; a complete binding is not a quality pass.
"""
from pathlib import Path
import argparse
import hashlib
import json


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build(selection_path):
    selection_path = Path(selection_path).resolve()
    config = read(selection_path)
    base = selection_path.parent
    sources, bindings = {}, {}

    def add_source(source):
        old = sources.get(source['id'])
        require(old is None or old == source, 'Conflicting immutable source')
        sources[source['id']] = source

    def add_binding(binding):
        key = binding['scene'], binding['frame'], binding['pass']
        require(key not in bindings, 'Ambiguous selected binding: ' + str(key))
        bindings[key] = binding

    for entry in config.get('native', []):
        folder = (base / entry['collection']).resolve()
        report = read(folder / 'collection.json')
        require(not report['errors'], 'Collector reported errors')
        selected = read(folder.parent / 'selection.json')
        metadata = {x['metadata']['id']: x['metadata'] for x in selected['artifacts']}
        records = {(r['receipt']['scene'], r['receipt']['frame'], r['receipt']['pass']): r
                   for r in report['frames']}
        for scope in entry['include']:
            for frame in scope['frames']:
                key = scope['scene'], frame, scope['pass']
                require(key in records, 'Missing verified position: ' + str(key))
                row = records[key]
                r, artifact = row['receipt'], metadata[row['artifact_id']]
                require(sha(folder / row['file']) == r['png_sha256'], 'Changed selected PNG')
                require(r['run_id'] == artifact['workflow_run']['id'], 'Producer run mismatch')
                require(r['source_commit'] == artifact['workflow_run']['head_sha'], 'Producer SHA mismatch')
                source = dict(id='native_' + str(artifact['id']), artifact_id=artifact['id'],
                              artifact_name=artifact['name'], zip_sha256=artifact['digest'][7:],
                              run_id=r['run_id'], run_attempt=r['run_attempt'],
                              source_commit=r['source_commit'], receipt_format='native-v1',
                              receipts='metadata/receipts.json')
                track = folder / 'artifacts' / str(artifact['id']) / 'metadata/background_state_track.json'
                if track.exists():
                    source['state_track'] = dict(path='metadata/background_state_track.json', sha256=sha(track))
                add_source(source)
                add_binding(dict(source=source['id'], scene=r['scene'], frame=frame,
                                 **{'pass': r['pass']}, png_sha256=r['png_sha256'],
                                 dependency_sha256=r['dependency_sha256']))

    reuse = config.get('legacy_reuse')
    if reuse:
        directory = (base / reuse['directory']).resolve()
        allowed = set(reuse['scenes'])
        require(allowed <= {'S07', 'S10', 'S18', 'S20', 'S21', 'S22'}, 'Legacy actor reuse prohibited')
        legacy = {s['id']: s for s in read(directory / 'reusable_sources.json')}
        for binding in read(directory / 'reusable_bindings.json'):
            if binding['scene'] in allowed:
                add_source(legacy[binding['source']])
                add_binding(binding)

    rows = []
    for plan in config['positions']:
        row = {'frame': plan['frame'], 'recipe': plan['recipe']}
        roles = list({'integrated': ('native',), 'layers': ('background', 'foreground'),
                     'dissolve': ('previous', 'background', 'foreground')}[plan['recipe']])
        if 'matte' in plan:
            roles.append('matte')
        if 'actor_restore' in plan:
            roles.append('actor_restore')
        for name in roles:
            key = tuple(plan[name])
            require(key in bindings, 'Unbound finishing input: ' + str(key))
            row[name] = bindings[key]
        for name in ('foreground_alpha', 'background_mix', 'blur', 'foreground_smear'):
            if name in plan:
                row[name] = plan[name]
        rows.append(row)
    require([r['frame'] for r in rows] == list(range(1, 600)), 'Need exactly 599 ordered positions')
    optical = read(base / config['optical_configuration'])
    result = dict(schema='dream-house.finish/v1', authorized=True, id=config['id'],
                  project='dream-house', mode='render', fps=24, frame_count=599,
                  size=[1080, 1920], chunk_frames=60, parallel=config.get('parallel', 20),
                  frames=rows, sources=list(sources.values()), audio=config['audio'],
                  proof_frames=config.get('proof_frames', []))
    for name in ('fonts', 'title', 'captions', 'caption_font_size', 'caption_location',
                 'caption_outline_width', 'effects'):
        if name in optical:
            result[name] = optical[name]
    if 'captions' in config:
        result['captions'] = config['captions']
    used = {row[name]['source'] for row in rows for name in ('native', 'background', 'foreground', 'previous', 'matte', 'actor_restore') if name in row}
    result['sources'] = [s for s in result['sources'] if s['id'] in used]
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--selection', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = build(args.selection)
    Path(args.output).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(frames=len(result['frames']), sources=len(result['sources']),
                         request=result['id'], visual_gate='NOT_REVIEWED')))
