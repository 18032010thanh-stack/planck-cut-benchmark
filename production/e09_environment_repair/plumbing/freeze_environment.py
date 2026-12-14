#!/usr/bin/env python3
"""Use the existing whole-film review/freeze gates for the explicit E09 mode."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camera_replacement_contract as contract
assert Path(contract.__file__).resolve() == HERE / 'camera_replacement_contract.py'


def main():
    path = HERE.parents[1] / 'environment_freeze/freeze_environment.py'
    spec = importlib.util.spec_from_file_location('_e09_freeze_environment', path)
    impl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(impl)
    impl.CAMERA_MODE = contract.MODE
    impl.main()


if __name__ == '__main__':
    main()
