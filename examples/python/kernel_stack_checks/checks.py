"""Release checks for a model-serving image: stack compatibility and kernel output contracts. Author: Sandeep Belgavi.

Part 1 checks a stack manifest (installed and build-time versions recorded together) against
declared requirements. Part 2 compares candidate "kernels" with a float64 reference using
dtype-aware tolerances on aligned AND boundary shapes. The kernels are pure-Python stand-ins: half
precision is emulated with struct's IEEE 754 binary16 ('e') format. No GPU is used.
"""
import math, random, struct


def v(s):
    return tuple(int(x) for x in str(s).split('.'))


def check_stack(stack, requires):
    """stack: recorded facts about one image on one node. requires: what the kernel library declares.
    Returns a list of problems, each naming the missing capability or mismatched pair."""
    problems = []
    if v(stack['compute_capability']) < v(requires['min_compute_capability']):
        problems.append(f"GPU compute capability {stack['compute_capability']} is below the {requires['min_compute_capability']} the kernel path needs")
    if v(stack['framework_build_cuda']) < v(requires['min_framework_build_cuda']):
        problems.append(f"framework was built against CUDA {stack['framework_build_cuda']}, the library needs {requires['min_framework_build_cuda']} or newer "
                        f"(the host runtime {stack['cuda_runtime']} does not change what the framework was built against)")
    if v(stack['cuda_runtime']) > v(stack['driver_max_cuda']):
        problems.append(f"CUDA runtime {stack['cuda_runtime']} is newer than the driver supports ({stack['driver_max_cuda']})")
    if stack['library_built_for_framework'] != stack['framework_version']:
        problems.append(f"kernel library binary was built for framework {stack['library_built_for_framework']}, installed is {stack['framework_version']} (ABI risk)")
    return problems


def f16(x):
    """Round a Python float to the nearest binary16 value."""
    return struct.unpack('<e', struct.pack('<e', x))[0]


def ref_dot(a, b):
    return math.fsum(x * y for x, y in zip(a, b))


def kernel_fp32_accumulate(a, b):
    """fp16 inputs, wide accumulation, fp16 output (a correct reference-like kernel)."""
    return f16(ref_dot([f16(x) for x in a], [f16(y) for y in b]))


def kernel_fp16_accumulate(a, b):
    """fp16 inputs AND fp16 running sum: error grows with the reduction length."""
    s = 0.0
    for x, y in zip(a, b):
        s = f16(s + f16(f16(x) * f16(y)))
    return s


def kernel_tiled_drops_tail(a, b, tile=64):
    """Wide accumulation in tiles of 64; a bug skips the last partial tile."""
    k = (len(a) // tile) * tile
    return f16(ref_dot([f16(x) for x in a[:k]], [f16(y) for y in b[:k]]))


TOLERANCE = {'float16': {'rtol': 1e-2, 'atol': 1e-2}}   # loose enough for one fp16 rounding of the output


def close(got, want, dtype='float16'):
    t = TOLERANCE[dtype]
    return abs(got - want) <= t['atol'] + t['rtol'] * abs(want)


def run_contract(kernel, lengths, cases=20, seed=3):
    """Compare a kernel with the float64 reference of the fp16-rounded inputs on each length."""
    rng = random.Random(seed)
    report = {}
    for k in lengths:
        bad, worst = 0, 0.0
        for _ in range(cases):
            a = [rng.uniform(-1, 1) for _ in range(k)]
            b = [rng.uniform(-1, 1) for _ in range(k)]
            want = ref_dot([f16(x) for x in a], [f16(y) for y in b])
            got = kernel(a, b)
            worst = max(worst, abs(got - want))
            bad += not close(got, want)
        report[k] = {'failed': bad, 'cases': cases, 'max_abs_error': float(f'{worst:.4g}')}
    return report
