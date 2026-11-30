"""Stack manifests and kernel output contracts for one serving-image change. Author: Sandeep Belgavi."""
import json
from checks import check_stack, run_contract, kernel_fp32_accumulate, kernel_fp16_accumulate, kernel_tiled_drops_tail

# Synthetic requirement and stacks. The second stack mirrors the shape of a FlashAttention report
# summarised in arXiv 2611.09280 (host CUDA 11.6, framework built against CUDA 11.3).
REQUIRES = {'min_compute_capability': '8.0', 'min_framework_build_cuda': '11.6'}
STACKS = {
    'current image on A-series node': {'compute_capability': '8.0', 'driver_max_cuda': '12.4', 'cuda_runtime': '12.1',
                                       'framework_version': '2.9.1', 'framework_build_cuda': '12.1', 'library_built_for_framework': '2.9.1'},
    'framework wheel built for older CUDA': {'compute_capability': '8.0', 'driver_max_cuda': '12.4', 'cuda_runtime': '11.6',
                                             'framework_version': '2.9.1', 'framework_build_cuda': '11.3', 'library_built_for_framework': '2.9.1'},
    'same image scheduled on an older GPU': {'compute_capability': '7.0', 'driver_max_cuda': '12.4', 'cuda_runtime': '12.1',
                                             'framework_version': '2.9.1', 'framework_build_cuda': '12.1', 'library_built_for_framework': '2.9.1'},
    'runtime newer than the node driver': {'compute_capability': '8.0', 'driver_max_cuda': '12.2', 'cuda_runtime': '12.4',
                                           'framework_version': '2.9.1', 'framework_build_cuda': '12.4', 'library_built_for_framework': '2.9.1'},
    'framework upgraded, library not rebuilt': {'compute_capability': '8.0', 'driver_max_cuda': '12.4', 'cuda_runtime': '12.1',
                                                'framework_version': '2.10.0', 'framework_build_cuda': '12.1', 'library_built_for_framework': '2.9.1'},
}
ALIGNED = [64, 128, 512, 4096]
BOUNDARY = [1, 63, 65, 1000, 4097]


def main():
    out = {'stack_checks': {name: check_stack(s, REQUIRES) for name, s in STACKS.items()}, 'kernels': {}}
    for name, k in (('fp32 accumulate', kernel_fp32_accumulate), ('fp16 accumulate', kernel_fp16_accumulate),
                    ('tiled, drops the last partial tile', kernel_tiled_drops_tail)):
        out['kernels'][name] = {'aligned_lengths': run_contract(k, ALIGNED), 'boundary_lengths': run_contract(k, BOUNDARY)}
    print(json.dumps(out, indent=2))
    return out


if __name__ == '__main__':
    main()
