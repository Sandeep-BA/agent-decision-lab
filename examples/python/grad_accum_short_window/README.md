# grad_accum_short_window

**Author: Sandeep Belgavi**

Companion to the guide *Transformers 5.27.1: Gradient Accumulation Leaked Across Epochs With an IterableDataset* on aicassindra.com
(https://aicassindra.com/blogs/llm/transformers_5_27_1_iterable_gradient_accumulation.html).

`grad_probe.py` trains a one-parameter model on CPU with Hugging Face `Trainer`, batch size 1, once with a sized dataset and once with an `IterableDataset`. Every batch contributes the same gradient, so a correctly stepped accumulation window always shows 1.0 at the optimizer. A callback records the gradient in `on_pre_optimizer_step`. `window_model.py` is a pure-Python model of the same step pattern, used by the interactive lab beside the guide.

Files: grad_probe.py, window_model.py, test_grad_accum.py, expected_output_5.27.0.json, expected_output_5.27.1.json, expected_output.json (copy of the 5.27.1 recording).

## Prerequisites

Python 3.11 or newer; recorded with CPython 3.13.5 on Windows, CPU only. `requirements.txt` pins transformers 5.27.1, torch 2.15.0 and accelerate 1.16.0. To see the old behaviour, install `transformers==5.27.0` in a second virtual environment. Nothing is downloaded at run time.

## Run

```
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt     # bin/python on Linux and macOS
.venv/Scripts/python grad_probe.py
.venv/Scripts/python grad_probe.py 10 4 6
.venv/Scripts/python -m unittest -v
```

## Expected results

Gradient value at each optimizer step, iterable dataset (the sized dataset shows 1.0 at every step in both versions):

| Batches per pass | Accumulation | max_steps | 5.27.0 | 5.27.1 |
| --- | --- | --- | --- | --- |
| 10 | 4 | 6 | 1, 1, 2, 1, 2, 1 | all 1 |
| 10 | 3 | 8 | 1, 1, 1, 2, 1, 1, 2, 1 | all 1 |
| 7 | 2 | 7 | 1, 1, 1, 2, 1, 1, 2 | all 1 |
| 9 | 4 | 5 | 1, 1, 2, 1, 2 | all 1 |
| 12 | 5 | 6 | 1, 1, 2, 1, 2, 1 | all 1 |

On 5.27.0 the short last window of each pass is run but not stepped; its gradient joins the first step of the next pass.

## Tests

Four model tests (both recordings reproduced, full windows never leak, one doubled step per pass, input checks) run without third-party packages. One Trainer test runs the probe for 10/4/6 against the installed version; it is skipped when transformers is not installed.

## Limitations

- One process, CPU, constant gradients. It shows what reaches the optimizer, not the effect on model quality.
- The pure-Python model assumes at least as many batches per pass as the accumulation count.
- Distributed runs count batches per process; test those with the real loader.
