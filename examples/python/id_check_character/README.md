# id_check_character

**Author: Sandeep Belgavi**

Companion to the guide *Give Agent Tools IDs That Fail Loudly: Type Prefixes and a Check Character* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_tool_ids_prefix_check_character.html).

`case_ids.py` encodes a record number as `<type>_<body><check>`, validates ids in the order type, shape, check symbol, seen in this run, exists, and counts undetected errors for no check, Luhn mod 32 and a mod 37 check symbol.

Files: case_ids.py, test_case_ids.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13 on Windows 11.

## Run

```
python case_ids.py
python case_ids.py --json
python -m unittest -v
```

## Expected output

```
copied exactly                      case_4K5H23Y    OK
lower case                          case_4k5h23y    OK
two characters swapped              case_45KH23Y    BAD_CHECK
one character changed               case_4K5H29Y    BAD_CHECK
order id in a case argument         ord_4K5H234     WRONG_TYPE
order body with a case prefix       case_4K5H234    BAD_CHECK
plain number                        154321987       MALFORMED
real case, never read in this run   case_4K5H24Z    NOT_IN_RUN

none    substitution=74400/74400  adjacent_swap=1935/1935  type_swap=1200/1200  jump_swap=1555/1555  invented=1.0000
luhn32  substitution=0/74400  adjacent_swap=4/1935  type_swap=0/1200  jump_swap=1555/1555  invented=0.0312
mod37   substitution=0/74400  adjacent_swap=0/1935  type_swap=0/1200  jump_swap=0/1555  invented=0.0271
```

## Tests

Seven tests: round trip and reading rules, mod 37 catches every error in four classes, Luhn misses some swaps, invented ids pass about one time in 37, the prefix is covered by the check, a valid id must also have been read in this run, and malformed input.

## Limitations

- The error rates are exact counts over 400 seeded random bodies, not a measurement of how any model makes mistakes.
- A check symbol is neither authorization nor proof that a record exists.
- The check alphabet includes `*~$=U`, which needs escaping in some contexts.
