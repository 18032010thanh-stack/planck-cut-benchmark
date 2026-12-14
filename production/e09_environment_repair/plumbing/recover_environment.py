"""Reuse the existing verified artifact reader with exact E08 baseline pins."""
import importlib.util
from pathlib import Path

from camera_replacement_contract import BASELINE_SOURCE, BASELINE_CONTRACT_SHA

SOURCE = BASELINE_SOURCE
CONTRACT_SHA = BASELINE_CONTRACT_SHA
REQUEST_SHA = '06e653d558863c5e7f7128e8962a9e503af329031fbd76bfad72f94d97ebfc92'
_path = Path(__file__).resolve().parents[2] / 'environment_recovery/recover_environment.py'
_spec = importlib.util.spec_from_file_location('_e09_baseline_artifact_reader', _path)
_impl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_impl)
_impl.SOURCE, _impl.REQUEST_SHA, _impl.CONTRACT_SHA = SOURCE, REQUEST_SHA, CONTRACT_SHA

SCENE, TIMELINE, ATTESTATION = _impl.SCENE, _impl.TIMELINE, _impl.ATTESTATION
read, write, sha, require = _impl.read, _impl.write, _impl.sha, _impl.require
verify_checkout, validate_selection = _impl.verify_checkout, _impl.validate_selection
encode_verified = _impl.encode_verified


def verify_receipt(folder, selected, job, contract, finish_schema, mapping,
                   contract_sha=CONTRACT_SHA):
    # Pass the new pin explicitly: the legacy function's default was bound at import.
    return _impl.verify_receipt(folder, selected, job, contract, finish_schema,
                                mapping, contract_sha)
