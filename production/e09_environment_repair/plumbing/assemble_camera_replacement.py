#!/usr/bin/env python3
"""Reuse verified E08/E09 collection, preserving the two actual producer sources."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera_replacement_contract as contract
import recover_environment as recovery
assert Path(contract.__file__).resolve() == HERE / 'camera_replacement_contract.py'
assert Path(recovery.__file__).resolve() == HERE / 'recover_environment.py'


def main():
    if not any(x == '--contract' or x.startswith('--contract=') for x in sys.argv[1:]):
        sys.argv.extend(['--contract', str(HERE.parents[1] /
            'e08_environment_repair/source_binding/render_source_contract.json')])
    path = HERE.parents[1] / 'environment_recovery/assemble_camera_replacement.py'
    spec = importlib.util.spec_from_file_location('_e09_assemble_camera_replacement', path)
    impl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(impl)
    impl.main()


if __name__ == '__main__':
    main()
