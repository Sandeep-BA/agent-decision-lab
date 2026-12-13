"""Pure-Python model of the gradient value each optimizer step sees. Author: Sandeep Belgavi.

Every batch contributes the same gradient and each window is normalised by the batches it holds,
so a correctly stepped window shows 1.0. In the buggy iterable path (Transformers 5.27.0), the short
last window of a pass is run but never stepped, and its 1.0 is added to the first step of the next pass.
Valid for batches_per_pass >= accum.
"""


def step_values(batches_per_pass, accum, max_steps, sized=True, fixed=True):
    n, k = batches_per_pass, accum
    if n < k or k < 1:
        raise ValueError('model assumes batches_per_pass >= accum >= 1')
    full, rest = divmod(n, k)
    windows = [k] * full + ([rest] if rest else [])
    stepped_short = sized or fixed
    values, carry = [], 0.0
    while True:
        for size in windows:
            if size < k and not stepped_short:
                carry = 1.0          # gradients stay in .grad, nothing zeroes them
                continue
            values.append(1.0 + carry)
            carry = 0.0
            if len(values) == max_steps:
                return values


if __name__ == '__main__':
    import json
    print(json.dumps({f'{n}/{k}/{s}': step_values(n, k, s, sized=False, fixed=False)
                      for n, k, s in [(10, 4, 6), (10, 3, 8), (7, 2, 7), (9, 4, 5), (12, 5, 6)]}))
