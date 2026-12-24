# fulltext_query_compiler

**Author: Sandeep Belgavi**

Companion to the guide *Agent Text in a Full-Text Search Is Query Syntax* on aicassindra.com
(https://aicassindra.com/blogs/system_design/agent_text_fulltext_query_syntax.html).

`search_tool.py` loads six synthetic help-desk cases into an SQLite FTS5 table with a hidden `staff_note` column, then runs fourteen agent-style queries two ways: passed raw to `MATCH`, and compiled by `compile_fts5`, which keeps words only, quotes each one, joins them with an operator chosen by a tool parameter, and restricts the match to the `title` and `body` columns.

All data is synthetic (Belgavi's Book Store). No secrets are needed: `.env.example` is empty on purpose.

Files: search_tool.py, test_search_tool.py, expected_output.txt, .env.example.

## Prerequisites

Python 3.10 or newer, standard library only; recorded with Python 3.13.5 on Windows 11. The SQLite version is the one bundled with Python (3.49.1 in the recorded run); FTS5 must be enabled, as it is in the python.org builds.

## Run

```
python search_tool.py
python search_tool.py --json
python -m unittest -v
```

## Expected output

```
sqlite 3.49.1
refund damaged           raw=['CASE-4101']                                        compiled=['CASE-4101']
refund OR gift           raw=['CASE-4101', 'CASE-4102', 'CASE-4103', 'CASE-4105'] compiled=[]
refund NOT damaged       raw=['CASE-4102', 'CASE-4105']                           compiled=[]
title:gift               raw=['CASE-4103']                                        compiled=[]
refund*                  raw=['CASE-4101', 'CASE-4102', 'CASE-4105']              compiled=['CASE-4101', 'CASE-4102', 'CASE-4105']
NEAR(refund policy, 3)   raw=['CASE-4102', 'CASE-4105']                           compiled=[]
don't refund             raw=error: fts5: syntax error near "'"                   compiled=[]
refund "policy           raw=error: unterminated string                           compiled=['CASE-4102', 'CASE-4105']
C++ primer               raw=error: fts5: syntax error near "+"                   compiled=['CASE-4106']
refund -damaged          raw=error: no such column: damaged                       compiled=['CASE-4101']
body:refund              raw=['CASE-4101', 'CASE-4102', 'CASE-4105']              compiled=[]
garden book or atlas     raw=[]                                                   compiled=[]
chargeback               raw=['CASE-4101']                                        compiled=[]
staff_note:chargeback    raw=['CASE-4101']                                        compiled=[]
any mode, "refund gift": ['CASE-4101', 'CASE-4102', 'CASE-4103', 'CASE-4105']
prefix, "refu": ['CASE-4101', 'CASE-4102', 'CASE-4105']
```

## Tests

Nine tests: operators in raw text, syntax errors from ordinary text, the hidden column, the compiled expression shape, eleven hostile strings that must not raise a database error, operator words searched as words, owned columns, ordinary text that now works, and limits.

## Limitations

- SQLite FTS5 only; the PostgreSQL tsquery results quoted in the guide were measured separately on PostgreSQL 18.4 and are not reproduced here.
- The word regex splits on apostrophes like the unicode61 tokenizer; other tokenizers need a matching rule.
- Ranking, phrases, proximity and exclusion are deliberately not exposed.
