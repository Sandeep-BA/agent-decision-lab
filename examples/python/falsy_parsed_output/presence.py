"""Tell a falsy structured answer apart from a missing one. Author: Sandeep Belgavi.

`first_parsed` and `damaged_count` are the helpers shown in the guide. `naive_wrapper`
and `safe_wrapper` are a toy application layer used by the tests: the naive one repeats
the common bugs (truthiness checks, `or` defaults, retry-until-truthy); the safe one
tests presence explicitly.
"""
from dataclasses import dataclass
from typing import Callable, Generic, TypeVar

T = TypeVar('T')
MISSING = object()  # identity sentinel: never equal to any parsed value


@dataclass(frozen=True)
class Parsed(Generic[T]):
    present: bool
    value: object = MISSING


def first_parsed(blocks: list[dict]) -> Parsed:
    """Return the first text block that carried a parsed value, falsy or not."""
    for b in blocks:
        if b.get('type') == 'text' and 'parsed' in b:
            return Parsed(True, b['parsed'])
    return Parsed(False)


def damaged_count(blocks: list[dict]) -> int:
    p = first_parsed(blocks)
    if not p.present:
        raise ValueError('model gave no structured answer')
    return p.value  # 0 is a valid count


def naive_wrapper(call: Callable[[], list[dict]], default, max_calls: int = 3):
    """Typical buggy wrapper: retries while the answer is falsy, then falls back with `or`."""
    calls = 0
    answer = None
    while calls < max_calls:
        calls += 1
        blocks = call()
        answer = next((b['parsed'] for b in blocks if b.get('parsed')), None)
        if answer:
            break
    return (answer or default), calls


def safe_wrapper(call: Callable[[], list[dict]], default, max_calls: int = 3):
    """Retries only when no structured answer is present at all."""
    calls = 0
    while calls < max_calls:
        calls += 1
        p = first_parsed(call())
        if p.present:
            return p.value, calls
    return default, calls
