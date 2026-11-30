"""Tests for the serving-image release checks. Author: Sandeep Belgavi."""
import json, subprocess, sys, unittest
from pathlib import Path
from checks import check_stack, run_contract, f16, kernel_fp32_accumulate, kernel_fp16_accumulate, kernel_tiled_drops_tail

HERE = Path(__file__).resolve().parent
OK = {'compute_capability': '8.0', 'driver_max_cuda': '12.4', 'cuda_runtime': '12.1', 'framework_version': '2.9.1',
      'framework_build_cuda': '12.1', 'library_built_for_framework': '2.9.1'}
REQ = {'min_compute_capability': '8.0', 'min_framework_build_cuda': '11.6'}


class StackTests(unittest.TestCase):
    def test_example_output_matches_expected(self):
        out = subprocess.run([sys.executable, 'example.py'], cwd=HERE, capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads((HERE / 'expected.json').read_text(encoding='utf-8')))

    def test_good_stack_passes(self):
        self.assertEqual(check_stack(OK, REQ), [])

    def test_build_time_cuda_is_checked_not_the_host_runtime(self):
        bad = dict(OK, cuda_runtime='11.6', framework_build_cuda='11.3')
        self.assertTrue(any('built against CUDA 11.3' in p for p in check_stack(bad, REQ)))

    def test_version_comparison_is_numeric(self):
        self.assertEqual(check_stack(dict(OK, framework_build_cuda='11.10'), REQ), [])

    def test_f16_rounding(self):
        self.assertEqual(f16(1.0 + 2 ** -11), 1.0)        # halfway rounds to even
        self.assertEqual(f16(1.0 + 2 ** -10), 1.0 + 2 ** -10)

    def test_aligned_shapes_miss_the_tail_bug_and_boundary_shapes_catch_it(self):
        aligned = run_contract(kernel_tiled_drops_tail, [64, 512], cases=10)
        boundary = run_contract(kernel_tiled_drops_tail, [63, 1000], cases=10)
        self.assertEqual(sum(r['failed'] for r in aligned.values()), 0)
        self.assertGreater(sum(r['failed'] for r in boundary.values()), 10)

    def test_short_reductions_miss_fp16_accumulation_and_long_ones_catch_it(self):
        self.assertEqual(run_contract(kernel_fp16_accumulate, [64], cases=10)[64]['failed'], 0)
        self.assertGreater(run_contract(kernel_fp16_accumulate, [4096], cases=10)[4096]['failed'], 0)

    def test_wide_accumulation_passes_everywhere(self):
        r = run_contract(kernel_fp32_accumulate, [1, 63, 4097], cases=10)
        self.assertEqual(sum(x['failed'] for x in r.values()), 0)


if __name__ == '__main__':
    unittest.main()
