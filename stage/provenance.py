"""Immutable identities for native frames and assembled reels (no Blender dependency).

Frame schema ``dream-house.frame/v1`` requires:
  schema, scene, frame (1 based), pass, source_commit, scene_source,
  archive_commit, environment_commit, artifact_id, scene_sha256,
  pose_sha256, camera_sha256, state_sha256, render_sha256,
  library_version, action_version, dependencies, dependency_sha256,
  run_id, run_attempt, path, png_sha256, visual_gate.

``scene_source='artifact'`` requires a positive artifact_id, an immutable
environment_commit, and archive_commit=None. ``scene_source='archive'`` requires
the actual immutable archive_commit and artifact_id=None. environment_commit is
still required to identify the environment baseline. scene_sha256 always hashes
the scene bytes actually loaded, not an unrelated archived Blender file.

pose/camera/state hashes describe evaluated frame data. render_sha256 covers
runtime/build, settings, passes and seed. For an actor-free pass, hash an explicit
empty pose and use library_version=action_version='none'; this is a declaration,
not proof that the image contains no actor. dependencies maps relevant source or
asset names to SHA-256 hashes. Its closure excludes the global source commit and
producer run: unchanged content can be reused only when the expected entry also
explicitly allowlists the producing source commit.

Expected entries contain scene/frame/pass, dependency_sha256 and source_allowlist
(full Git SHAs). Other schema fields may be supplied as exact pins. Do not invent
missing closure data for legacy receipts: legacy records fail this schema and
must retain a separate, explicitly limited validation status.

validate_record(record, expected, root=None) returns a normalized copy. With root
it verifies the PNG bytes; without root it validates metadata only. select_records
accepts expected entries as a sequence or a mapping keyed by (scene, frame, pass).
It returns that keyed mapping, rejects missing/unexpected layers, and deduplicates
equivalent receipts deterministically by lowest run/attempt/path/source. Every
candidate is validated before selection, including files already in a cache.

Reels declare start/end, every frame in order, path and video_sha256. Reel checks
establish exact coverage and byte identity, not visual or audio acceptance. Raw
frame visual_gate must remain NOT_REVIEWED. Independent QA evidence owns approval.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from pathlib import Path, PurePosixPath
from typing import Any

SCHEMA = 'dream-house.frame/v1'
FrameKey = tuple[str, int, str]
_SHA256 = re.compile(r'[0-9a-f]{64}\Z')
_COMMIT = re.compile(r'[0-9a-f]{40}\Z')
_LABEL = re.compile(r'[A-Za-z][A-Za-z0-9_.-]*\Z')
_HASH_FIELDS = ('scene_sha256', 'pose_sha256', 'camera_sha256',
                'state_sha256', 'render_sha256')
_CLOSURE_FIELDS = (*_HASH_FIELDS, 'library_version', 'action_version',
                   'dependencies')
_REQUIRED = frozenset((
    'schema', 'scene', 'frame', 'pass', 'source_commit', 'scene_source',
    'archive_commit', 'environment_commit', 'artifact_id', *_CLOSURE_FIELDS,
    'dependency_sha256', 'run_id', 'run_attempt', 'path', 'png_sha256',
    'visual_gate',
))


class ProvenanceError(ValueError):
    """A frame, its expected identity, or its assembly provenance is invalid."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ProvenanceError(message)


def canonical_sha256(value: Any) -> str:
    """Hash finite JSON data with stable key ordering and UTF-8 serialization."""
    try:
        payload = json.dumps(value, sort_keys=True, ensure_ascii=False,
                             separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (TypeError, ValueError) as exc:
        raise ProvenanceError(f'Non-canonical JSON data: {exc}') from exc
    return hashlib.sha256(payload).hexdigest()


def _hash(value: Any, field: str, *, commit: bool = False) -> str:
    pattern = _COMMIT if commit else _SHA256
    _require(isinstance(value, str) and pattern.fullmatch(value) is not None,
             f'{field} must be a full lowercase {"Git SHA" if commit else "SHA-256"}')
    return value


def _positive(value: Any, field: str, *, string_ok: bool = False) -> int:
    if string_ok and isinstance(value, str) and re.fullmatch(r'[1-9][0-9]*', value):
        value = int(value)
    _require(type(value) is int and value > 0, f'{field} must be a positive integer')
    return value


def frame_key(record: Mapping[str, Any]) -> FrameKey:
    _require(isinstance(record, Mapping), 'Frame entry must be an object')
    for field in ('scene', 'pass'):
        value = record.get(field)
        _require(isinstance(value, str) and _LABEL.fullmatch(value) is not None,
                 f'Invalid {field}: {value!r}')
    return (record['scene'], _positive(record.get('frame'), 'frame'), record['pass'])


def dependency_sha256(record: Mapping[str, Any]) -> str:
    """Compute the pixel dependency closure; global commit/run are not pixel inputs."""
    for field in _HASH_FIELDS:
        _hash(record.get(field), field)
    for field in ('library_version', 'action_version'):
        _require(isinstance(record.get(field), str) and bool(record[field].strip()),
                 f'{field} must be declared (use none for an actor-free pass)')
    deps = record.get('dependencies')
    _require(isinstance(deps, Mapping) and bool(deps),
             'dependencies must declare a nonempty source/asset hash closure')
    for name, digest in deps.items():
        _require(isinstance(name, str) and bool(name), 'Invalid dependency name')
        _hash(digest, f'dependencies[{name!r}]')
    return canonical_sha256({field: record[field] for field in _CLOSURE_FIELDS})


def _relative_path(value: Any, suffix: str) -> PurePosixPath:
    _require(isinstance(value, str) and bool(value) and '\\' not in value,
             'path must be a nonempty portable relative path')
    path = PurePosixPath(value)
    _require(not path.is_absolute() and '..' not in path.parts
             and path.suffix.lower() == suffix, f'Unsafe or wrong-type path: {value!r}')
    return path


def _verify_file(root: str | Path, relative: str, digest: str, suffix: str,
                 size: Any = None) -> None:
    rel = _relative_path(relative, suffix)
    root_path = Path(root).resolve()
    file_path = root_path.joinpath(*rel.parts)
    cursor = root_path
    for part in rel.parts:
        cursor = cursor / part
        _require(not cursor.is_symlink(), f'Symlink in artifact path: {relative}')
    _require(file_path.resolve().is_relative_to(root_path) and file_path.is_file(),
             f'Missing or escaping artifact: {relative}')
    if size is not None:
        _require(type(size) is int and size > 0 and file_path.stat().st_size == size,
                 f'Artifact size mismatch: {relative}')
    hasher = hashlib.sha256()
    with file_path.open('rb') as stream:
        if suffix == '.png':
            _require(stream.read(8) == b'\x89PNG\r\n\x1a\n', f'Invalid PNG: {relative}')
            stream.seek(0)
        for chunk in iter(lambda: stream.read(1 << 20), b''):
            hasher.update(chunk)
    _require(hasher.hexdigest() == digest, f'Artifact byte hash mismatch: {relative}')


def validate_record(record: Mapping[str, Any], expected: Mapping[str, Any],
                    root: str | Path | None = None) -> dict[str, Any]:
    key = frame_key(record)
    _require(_REQUIRED.issubset(record),
             f'{key}: missing required receipt fields {sorted(_REQUIRED.difference(record))}')
    _require(frame_key(expected) == key, f'{key}: unexpected scene/frame/pass')
    _require(record['schema'] == SCHEMA, f'{key}: unsupported frame schema')
    _require(record['visual_gate'] == 'NOT_REVIEWED',
             f'{key}: raw rendering receipt cannot promote visual approval')
    out = dict(record)
    _hash(out['source_commit'], 'source_commit', commit=True)
    _hash(out['environment_commit'], 'environment_commit', commit=True)
    source = out['scene_source']
    if source == 'artifact':
        _require(out['archive_commit'] is None,
                 f'{key}: artifact-loaded scene must not claim an archive was loaded')
        out['artifact_id'] = _positive(out['artifact_id'], 'artifact_id', string_ok=True)
    elif source == 'archive':
        _hash(out['archive_commit'], 'archive_commit', commit=True)
        _require(out['artifact_id'] is None,
                 f'{key}: archive-loaded scene must not claim an artifact was loaded')
    else:
        raise ProvenanceError(f'{key}: scene_source must be artifact or archive')
    for field in ('run_id', 'run_attempt'):
        out[field] = _positive(out[field], field, string_ok=True)
    _relative_path(out['path'], '.png')
    _hash(out['png_sha256'], 'png_sha256')
    declared = _hash(out['dependency_sha256'], 'dependency_sha256')
    _require(dependency_sha256(out) == declared, f'{key}: corrupt dependency closure')
    _require(declared == _hash(expected.get('dependency_sha256'), 'expected dependency_sha256'),
             f'{key}: stale dependency closure')
    allowed = expected.get('source_allowlist')
    _require(isinstance(allowed, (list, tuple)) and bool(allowed),
             f'{key}: explicit nonempty source_allowlist required')
    for commit in allowed:
        _hash(commit, 'source_allowlist commit', commit=True)
    _require(out['source_commit'] in allowed, f'{key}: source commit is not allowlisted')
    for field, value in expected.items():
        _require(field in _REQUIRED or field in ('source_allowlist', 'bytes'),
                 f'{key}: unknown expected pin {field!r}')
        if field != 'source_allowlist':
            _require(out.get(field) == value, f'{key}: expected pin mismatch for {field}')
    if root is not None:
        _verify_file(root, out['path'], out['png_sha256'], '.png', out.get('bytes'))
    return out


def _expected_index(expected_records: Iterable[Mapping[str, Any]] |
                    Mapping[FrameKey, Mapping[str, Any]]) -> dict[FrameKey, Mapping[str, Any]]:
    indexed: dict[FrameKey, Mapping[str, Any]] = {}
    if isinstance(expected_records, Mapping):
        entries = expected_records.items()
    else:
        entries = ((None, entry) for entry in expected_records)
    for declared_key, entry in entries:
        key = frame_key(entry)
        _require(declared_key is None or declared_key == key,
                 f'Expected mapping key disagrees with entry: {declared_key!r}')
        _require(key not in indexed, f'Duplicate expected frame/pass: {key}')
        indexed[key] = entry
    _require(bool(indexed), 'Expected frame/pass list must not be empty')
    return indexed


def select_records(records: Iterable[Mapping[str, Any]],
                   expected_records: Iterable[Mapping[str, Any]] |
                   Mapping[FrameKey, Mapping[str, Any]],
                   root: str | Path | None = None) -> dict[FrameKey, dict[str, Any]]:
    expected = _expected_index(expected_records)
    selected: dict[FrameKey, dict[str, Any]] = {}
    rank = lambda r: (r['run_id'], r['run_attempt'], r['path'], r['source_commit'])
    for candidate in records:
        key = frame_key(candidate)
        _require(key in expected, f'Unexpected frame/pass: {key}')
        record = validate_record(candidate, expected[key], root)
        prior = selected.get(key)
        if prior is not None:
            _require((prior['dependency_sha256'], prior['png_sha256']) ==
                     (record['dependency_sha256'], record['png_sha256']),
                     f'Conflicting receipts for frame/pass: {key}')
            if rank(record) >= rank(prior):
                continue
        selected[key] = record
    missing = set(expected).difference(selected)
    _require(not missing, f'Missing required frame/pass layers: {sorted(missing)}')
    return {key: selected[key] for key in sorted(selected)}


def validate_reels(reels: Iterable[Mapping[str, Any]], expected_frames: Iterable[int],
                   root: str | Path | None = None) -> list[dict[str, Any]]:
    """Check declared per-frame coverage and optional video bytes, never aesthetic QA."""
    expected = [_positive(f, 'expected reel frame') for f in expected_frames]
    _require(bool(expected) and len(expected) == len(set(expected)),
             'Expected reel timeline must be nonempty and contain unique frames')
    positions = {frame: index for index, frame in enumerate(expected)}
    occupied: set[int] = set()
    checked = []
    for raw in reels:
        _require(isinstance(raw, Mapping), 'Reel entry must be an object')
        reel = dict(raw)
        start = _positive(reel.get('start'), 'reel start')
        end = _positive(reel.get('end'), 'reel end')
        _require(start <= end, 'Reel range is reversed')
        frames = reel.get('frames')
        _require(isinstance(frames, list) and all(type(f) is int for f in frames)
                 and frames == list(range(start, end + 1)),
                 f'Reel {start}-{end}: missing, duplicate, or unordered frame indices')
        _require(set(frames).issubset(positions), f'Reel {start}-{end}: unexpected frame')
        _require(not occupied.intersection(frames), f'Reel {start}-{end}: overlapping frames')
        _relative_path(reel.get('path'), '.mp4')
        _hash(reel.get('video_sha256'), 'video_sha256')
        if root is not None:
            _verify_file(root, reel['path'], reel['video_sha256'], '.mp4', reel.get('bytes'))
        occupied.update(frames)
        checked.append(reel)
    _require(occupied == set(expected), f'Missing reel frames: {sorted(set(expected) - occupied)}')
    checked.sort(key=lambda r: positions[r['start']])
    _require([f for r in checked for f in r['frames']] == expected,
             'Assembled reel frame order differs from expected timeline')
    return checked
