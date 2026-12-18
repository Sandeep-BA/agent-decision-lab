# refund_calculation_grounding

**Author: Sandeep Belgavi**

Companion to the guide *Keep Refund Arithmetic Out of the Model: A Calculation Service and a Numeric Grounding Check* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_refund_arithmetic_calculation_service.html).

`refund_calc.py` computes a partial refund for help-desk case CASE-4107 in integer cents and basis points, under three rounding policies, and repeats the same steps in binary floating point. `grounding_check` extracts every money amount from a drafted reply and allows the reply only if each amount is a figure the calculator published for this case and the total is stated. The interactive lab runs a JavaScript port of the same integer arithmetic.

Files: refund_calc.py, test_refund_calc.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13 on Windows 11. Standard library only. No model is called; the drafts are fixed strings.

## Run

```
python refund_calc.py
python refund_calc.py --json
python -m unittest -v
```

## Expected output

```
half_up/per_line/exact     items=$18.96  tax=$1.57  total=$20.53
half_even/per_line/exact   items=$18.96  tax=$1.57  total=$20.53
half_up/on_total/exact     items=$18.96  tax=$1.56  total=$20.52
half_up/per_line/float     items=$18.95  tax=$1.56  total=$20.51
draft grounded       -> send
draft model_math     -> block_unknown_amount $20.54
draft forgot_coupon  -> block_unknown_amount $22.30
draft no_amount      -> block_missing_total
```

## Tests

Six tests: the three policies and float give 20.53, 20.53, 20.52 and 20.51, the exact tie that float misses, both rounding modes, the four draft verdicts, an amount from another policy is blocked, and invalid returns are rejected.

## Limitations

- The money regex only reads amounts written as $N.NN; a production check must also handle other currencies, words and percentages.
- Which rounding policy is correct is a business and tax decision; the example only shows that the choice changes the cent.
- Order data is synthetic.
