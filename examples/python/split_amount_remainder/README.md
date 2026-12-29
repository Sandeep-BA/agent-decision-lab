# split_amount_remainder

**Author: Sandeep Belgavi**

Companion to the guide *An Agent Split an Amount and the Lines No Longer Add Up* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_split_amount_remainder.html).

`split.py` splits a whole-number amount over weighted lines with five rounding methods, checks the sum, and gives the share of one line back unit by unit in two ways.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: split.py, vectors.json, test_split.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only.

## Run

```
python split.py
python -m unittest -v
python split.py --vectors > vectors.json
```

## Expected output

`expected_output.txt`: rounding each line gives a wrong sum in 21,812 of 45,000 splits; the largest remainder method and the running total always add up.

## Tests

Six tests: known splits, the whole grid for two methods, a part that shrinks when the amount grows, reversals, grid counts with `vectors.json`, and invalid input.

## Limitations

- Whole-number amounts and weights that are not negative.
- The grid is a chosen set (amounts 1 to 60, three or four weights from 1 to 5), so the counts are not rates from a real system.
- Tax and legal rounding rules are not covered.
