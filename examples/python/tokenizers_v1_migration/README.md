# tokenizers_v1_migration

**Author: Sandeep Belgavi**

Companion to the guide *Migrating to Hugging Face tokenizers 1.0: Token Id Parity and the Smaller API* on aicassindra.com
(https://aicassindra.com/blogs/transformers/tokenizers_1_0_migration_parity.html).

`probe.py` encodes a corpus and 19 short multilingual strings with five published tokenizers, records a hash of all token ids, tries the calls that changed, and times a first and a second pass on one core. `compare.py` compares two runs. The recorded files are from tokenizers 0.23.3 and 1.0.1.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, compare.py, measured_0.23.3.json, measured_1.0.1.json, test_measured.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer, and one virtual environment per version (recorded with Python 3.13 on Windows 11). Download `tokenizer.json` of openai-community/gpt2, Qwen/Qwen3-0.6B, google-bert/bert-base-uncased, google-t5/t5-small and FacebookAI/xlm-roberta-base from the Hugging Face Hub into one folder, named `owner_model.json`.

## Run

```
python compare.py measured_0.23.3.json measured_1.0.1.json
python -m unittest -v
python -m venv old && old/bin/pip install tokenizers==0.23.3
python -m venv new && new/bin/pip install tokenizers==1.0.1
old/bin/python probe.py TOKENIZER_DIR old.json
new/bin/python probe.py TOKENIZER_DIR new.json
python compare.py old.json new.json
```

## Expected output

`expected_output.txt`: identical ids for all documents and short strings on all five tokenizers, the timings, and each call on both versions.

## Tests

Four tests on the recorded files: same corpus, identical ids, the calls that moved, and the saved format.

## Limitations

- The corpus is the 623 README files this repository had when the runs were recorded, almost all English. A run today sees more files, so compare two runs made on the same checkout.
- One thread, one core, one laptop, median of three. Batch encoding with many threads was not timed.
- Five tokenizers. Parity for yours is what the probe is for.
