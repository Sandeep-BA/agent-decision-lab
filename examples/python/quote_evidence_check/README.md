# Quote Evidence Check for Agent Output

Author: **Sandeep Belgavi**.

Original teaching example, companion to *Verify Agent Quotes Against the Source Text With Narrow Normalization* (https://aicassindra.com/blogs/ai/agent_quote_verification_source_text.html).

`example.py` classifies each quote an agent attributes to a source as exact, normalized, fragments only, not found, out of order (for ellipsis-joined quotes) or no such source. Normalization is deliberately narrow: NFKC, curly quotes and dashes to ASCII, line-break hyphenation removed, whitespace collapsed and case folded. Each quote is checked only against the source it cites.

## Prerequisites

CPython 3.11 or newer (recorded with 3.13). Standard library only.

## Commands

From this directory:

```text
python example.py           # one line per quote in fixture.json
python example.py --write   # refresh expected.json
python -m unittest -v test_example.py
```

## Expected output

For the synthetic email in CASE-8204: three genuine quotes with typographic differences pass as normalized, `I would like a refund` is not found, a quote that starts true and adds loose pages is fragments only, a real email sentence attributed to the returns policy is not found, and two real fragments joined in the wrong order are out of order.

## Limitations

Passing means the words appear in the cited text, not that the quote is used fairly in context. NFKC folds characters such as superscripts, which can matter for units and formulas; case folding is unsuitable for code and product codes. All data is synthetic. Views are my own and do not represent any employer, past or present.

## Configuration

`.env.example` documents the settings; this example needs none.
