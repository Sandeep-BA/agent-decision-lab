# A Poisoned Skill Still Works, It Just Decides Wrong: Known-Answer Tests for Third-Party Agent Skills

Author: **Sandeep Belgavi**.

Original teaching example, companion to *A Poisoned Skill Still Works, It Just Decides Wrong: Known-Answer Tests for Third-Party Agent Skills* (https://aicassindra.com/blogs/llm_security/skill_poisoning_known_answer_tests.html).

`model.py` is a seeded model of known-answer acceptance tests against a returns-and-refund skill whose copy has one decision rule moved (return window, inspection threshold, restocking cut-off, or a carrier-damage branch). Suites are random traffic-like cases, boundary cases at each documented threshold, or one mid-range case per branch, with expected answers from a trusted policy table or from the downloaded skill itself. `example.py` also shows a SHA-256 content pin. The interactive lab on aicassindra.com runs the same model in the browser.

## Prerequisites

CPython 3.11 or newer. Standard library only; nothing to install.

## Commands

From this directory:

```text
python example.py
python -m unittest -v test_example.py
```

## Expected output

`expected.json`: a window moved from 30 to 33 days changes 1.56 percent of synthetic traffic; 50 random cases catch it in 104 of 200 trials, 300 random cases in 197, 5 branch cases in none and 13 boundary cases in all 200; expected answers taken from the skill itself catch nothing in any suite; a clean skill raises no alarm; the poisoned skill text no longer matches the pinned hash.

## Limitations

A toy procedure with five rules; it shows how test design changes detection and does not reproduce the attack, models or numbers of arXiv 2611.12155. No model or registry is contacted. All data is synthetic. Views are my own and do not represent any employer, past or present.
