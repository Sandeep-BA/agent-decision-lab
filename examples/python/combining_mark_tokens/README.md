# combining_mark_tokens

**Author: Sandeep Belgavi**

Companion to the guide *Keyword Memory Search Splits Words at Combining Marks* on aicassindra.com
(https://aicassindra.com/blogs/ai/keyword_memory_search_combining_marks.html).

`tokens.py` compares `re.findall(r"\w+")` with a tokenizer that keeps combining marks with their letters, on six synthetic help-desk notes and eight queries in Hindi, Kannada, Yoruba and French. `adk_memory.py` stores the same notes in ADK `InMemoryMemoryService` and prints what `search_memory` returns.

Files: tokens.py, adk_memory.py, test_tokens.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. The core module needs the standard library only. The ADK comparison was recorded with google-adk 2.16.1 and 2.17.0, each in its own virtual environment, with Python 3.13 on Windows 11.

## Run

On Linux or macOS, use `.venv-new/bin/python` in place of `.venv-new/Scripts/python`.

```
python tokens.py
python -m unittest -v
python -m venv .venv-new && .venv-new/Scripts/python -m pip install -r requirements.txt
.venv-new/Scripts/python adk_memory.py
.venv-new/Scripts/python -m unittest -v
python -m venv .venv-old && .venv-old/Scripts/python -m pip install google-adk==2.16.1
.venv-old/Scripts/python adk_memory.py
```

## Expected output

```
query      tokens with \w+        expected      regex_w                   with_marks
किताब      ['क', 'त', 'ब']        8101          8101,8104                 8101
वापसी      ['पस', 'व']            8102          8102                      8102
ಕನ್ನಡ      ['ಕನ', 'ನಡ']           8103          8103                      8103
ಪುಸ್ತಕ     ['ತಕ', 'ಪ', 'ಸ']       8103          8103                      8103
नमस्ते     ['त', 'नमस']           8104          8101,8104                 8104
ọ̀rọ̀      ['rọ', 'ọ']            8105          8105                      8105
café       ['café']               8106          8106                      8106
café      ['café']               8106          8106                      8106
wrong results over all queries: {'regex_w': 2, 'with_marks': 0}
google-adk 2.16.1
  किताब      CASE-8101, CASE-8104
  वापसी      CASE-8102
  ಕನ್ನಡ      CASE-8103
  ಪುಸ್ತಕ     CASE-8103, CASE-8106
  नमस्ते     CASE-8101, CASE-8104
  ọ̀rọ̀      CASE-8105
  café       CASE-8106
  café      CASE-8106
google-adk 2.17.0
  किताब      CASE-8101
  वापसी      CASE-8102
  ಕನ್ನಡ      CASE-8103
  ಪುಸ್ತಕ     CASE-8103
  नमस्ते     CASE-8104
  ọ̀rọ̀      CASE-8105
  café       CASE-8106
  café      CASE-8106
```

## Tests

Six tests: marks are not word characters for `re`, the fragments, a mark with no letter starts no word, the search table, a decomposed query after NFC, and the ADK search (skipped without google-adk).

## Limitations

- Six short notes show the mechanism, not how often it happens in real data.
- Scripts without spaces, such as Thai or Japanese, need a word segmenter, which is not covered.
- Lowercasing only; no case folding.
