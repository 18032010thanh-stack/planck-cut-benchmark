#!/usr/bin/env python3
"""Bind measured E09 evidence after the real source/request commit; no render."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera_replacement_contract as contract
assert Path(contract.__file__).resolve() == HERE / 'camera_replacement_contract.py'


def main():
    if not any(x == '--contract' or x.startswith('--contract=') for x in sys.argv[1:]):
        sys.argv.extend(['--contract', str(HERE.parents[1] /
            'e08_environment_repair/source_binding/render_source_contract.json')])
    path = HERE.parents[1] / 'environment_recovery/bind_camera_proof.py'
    spec = importlib.util.spec_from_file_location('_e09_bind_camera_proof', path)
    impl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(impl)
    impl.main()


if __name__ == '__main__':
    main()
