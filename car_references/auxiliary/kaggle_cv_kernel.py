"""Tiny synthetic tensor benchmark. No media, models, downloads or image output.

This file is a template; the isolated launcher binds PAYLOAD_JSON before upload.
Timings characterize these exact operations only, not Blender or production.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
import platform
import signal
import statistics
import subprocess
import time

PAYLOAD_JSON = "__CAR_PROBE_PAYLOAD_JSON__"
RESULT_NAME = "CV_UTILITY_RESULT.json"


class ProbeDeadline(Exception):
    pass


def deadline(*_):
    raise ProbeDeadline("Bounded utility runtime exhausted")


def main():
    started = time.perf_counter()
    payload = json.loads(PAYLOAD_JSON)
    spec = payload['probe']
    result = {
        'schema': 'CAR_PRIVATE_KAGGLE_CV_UTILITY_RESULT_V1',
        'binding': payload,
        'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'execution_environment': ('KAGGLE_AUXILIARY_KERNEL'
                                  if Path('/kaggle/working').is_dir() else 'LOCAL_AUXILIARY_CHECK'),
        'status': 'STARTED_NOT_PROVEN',
        'python_version': platform.python_version(),
        'synthetic_input_only': True,
        'source_media_uploaded': False,
        'ai_generation': False,
        'production_speed_claim': False,
        'production_gate_changed': False,
        'operations': ['float32 Sobel3x3 convolution', 'float32 bilinear affine warp'],
        'timing_scope': {
            'resident': 'Input, filter and warp grid already reside on the timed device; synchronized wall time.',
            'transfer_inclusive': 'CPU input to GPU; both operations; both results to CPU. Grid/filter remain resident.',
            'excludes': ['Kaggle queue/startup', 'torch import', 'input construction', 'Blender', 'file/media I/O'],
            'not_an_end_to_end_production_comparison': True,
        },
        'cases': [],
    }
    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(105)
    try:
        import torch
        import torch.nn.functional as F
        result.update(torch_version=str(torch.__version__), cuda_version=torch.version.cuda,
                      cuda_available=torch.cuda.is_available())
        torch.set_num_threads(spec['cpu_threads'])
        torch.set_num_interop_threads(1)
        torch.backends.cudnn.benchmark = False
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cuda.matmul.allow_tf32 = False
        result['cpu_threads'] = torch.get_num_threads()
        if not torch.cuda.is_available():
            result['status'] = 'GPU_UNAVAILABLE_NO_SPEED_CLAIM'
            return result
        gpu = torch.device('cuda:0')
        properties = torch.cuda.get_device_properties(gpu)
        result['hardware'] = {
            'cuda_device_count': torch.cuda.device_count(), 'devices_used': [0],
            'name': properties.name, 'total_memory_bytes': properties.total_memory,
            'compute_capability': [properties.major, properties.minor],
        }
        try:
            smi = subprocess.run(['nvidia-smi', '--query-gpu=name,driver_version,memory.total',
                                  '--format=csv,noheader,nounits'], capture_output=True,
                                 text=True, timeout=5)
            # Only fixed public hardware fields, never UUIDs, environment or account data.
            if smi.returncode == 0:
                result['hardware']['nvidia_smi_name_driver_memory'] = smi.stdout.strip().splitlines()[:4]
        except (FileNotFoundError, subprocess.TimeoutExpired):
            result['hardware']['nvidia_smi_available'] = False
        weights_cpu = torch.tensor([[-1., 0., 1., -2., 0., 2., -1., 0., 1.],
                                    [-1., -2., -1., 0., 0., 0., 1., 2., 1.]],
                                   dtype=torch.float32).reshape(2, 1, 3, 3) / 8.

        def timing(call, device):
            for _ in range(spec['warmups']):
                call()
            if device.type == 'cuda':
                torch.cuda.synchronize(device)
            samples = []
            for _ in range(spec['repeats']):
                begin = time.perf_counter()
                value = call()
                if device.type == 'cuda':
                    torch.cuda.synchronize(device)
                samples.append((time.perf_counter() - begin) * 1000)
            return {'samples_ms': samples, 'median_ms': statistics.median(samples),
                    'minimum_ms': min(samples), 'maximum_ms': max(samples)}, value

        for shape in spec['cases']:
            if time.perf_counter() - started > 80:
                raise ProbeDeadline()
            n, h, w = shape['batch'], shape['height'], shape['width']
            # Identical analytic numeric input is built on CPU and copied to GPU.
            # No source files, random models or generated raster assets are involved.
            x = torch.arange(w, dtype=torch.float32).reshape(1, 1, 1, w)
            y = torch.arange(h, dtype=torch.float32).reshape(1, 1, h, 1)
            b = torch.arange(n, dtype=torch.float32).reshape(n, 1, 1, 1)
            source = torch.remainder(17*x + 13*y + 29*b, 251) / 250.
            theta = torch.tensor([[.999, -.035, .01], [.035, .999, -.015]],
                                 dtype=torch.float32).unsqueeze(0).repeat(n, 1, 1)
            grid_cpu = F.affine_grid(theta, source.shape, align_corners=False)

            def operations(value, weights, grid):
                return (F.conv2d(value, weights, padding=1),
                        F.grid_sample(value, grid, mode='bilinear', padding_mode='border',
                                      align_corners=False))

            cpu_timing, reference = timing(lambda: operations(source, weights_cpu, grid_cpu),
                                           torch.device('cpu'))
            torch.cuda.reset_peak_memory_stats(gpu)
            source_gpu, weights_gpu, grid_gpu = (value.to(gpu) for value in
                                                 (source, weights_cpu, grid_cpu))
            gpu_timing, measured = timing(lambda: operations(source_gpu, weights_gpu, grid_gpu), gpu)

            def roundtrip():
                pair = operations(source.to(gpu), weights_gpu, grid_gpu)
                return tuple(value.cpu() for value in pair)

            transfer_timing, _ = timing(roundtrip, gpu)
            errors = {}
            for name, expected, actual in zip(('sobel', 'bilinear_warp'), reference, measured):
                actual = actual.cpu()
                difference = (expected - actual).abs()
                finite = bool(torch.isfinite(actual).all() and torch.isfinite(expected).all())
                maximum = float(difference.max())
                errors[name] = {'all_finite': finite, 'maximum_absolute_error': maximum,
                                'mean_absolute_error': float(difference.mean()),
                                'absolute_error_limit': spec['absolute_error_limit'],
                                'pass': finite and maximum <= spec['absolute_error_limit']}
            result['cases'].append({
                'shape_nchw': [n, 1, h, w], 'dtype': 'float32',
                'cpu_resident': cpu_timing, 'gpu_resident': gpu_timing,
                'gpu_transfer_inclusive': transfer_timing,
                'resident_cpu_over_gpu_ratio': cpu_timing['median_ms']/gpu_timing['median_ms'],
                'transfer_inclusive_cpu_over_gpu_ratio': cpu_timing['median_ms']/transfer_timing['median_ms'],
                'gpu_peak_allocated_bytes': torch.cuda.max_memory_allocated(gpu),
                'numeric_comparison': errors,
            })
            del source_gpu, weights_gpu, grid_gpu, reference, measured
        passed = all(item['pass'] for case in result['cases']
                     for item in case['numeric_comparison'].values())
        result['status'] = ('UTILITY_GPU_NUMERIC_PASS_NOT_PRODUCTION_SPEED_PROOF' if passed
                            else 'UTILITY_NUMERIC_MISMATCH')
        return result
    except ModuleNotFoundError as error:
        result.update(status='PREINSTALLED_DEPENDENCY_UNAVAILABLE', exception_type=type(error).__name__)
        return result
    except ProbeDeadline:
        result['status'] = 'BOUNDED_UTILITY_RUNTIME_EXHAUSTED'
        return result
    except Exception as error:
        # Exceptions are not allowed to dump environment values or unrelated data.
        result.update(status='UTILITY_FAILED', exception_type=type(error).__name__)
        return result
    finally:
        signal.alarm(0)
        result['elapsed_seconds'] = round(time.perf_counter()-started, 6)
        Path(RESULT_NAME).write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
        print(json.dumps({'status': result['status'], 'case_count': len(result['cases']),
                          'production_speed_claim': False}))


if __name__ == '__main__':
    main()
