# fastapi_string_params

**Author: Sandeep Belgavi**

Companion to the guide *FastAPI 0.169.1 Changes What a Union Type Returns for Query Text* on aicassindra.com
(https://aicassindra.com/blogs/networking/fastapi_0_169_1_string_mode_parameters.html).

`probe.py` records how one FastAPI version validates 26 parameter types from query text, one union in six places, and lists and models. Three recorded versions are included.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: probe.py, measured_0.168.5.json, measured_0.169.0.json, measured_0.169.1.json, test_measured.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer (recorded with 3.13) and the packages in requirements.txt. For a comparison, one environment per FastAPI version.

## Run

```
python -m unittest -v
pip install -r requirements.txt
python probe.py > my_version.json
```

## Expected output

The three recorded files. 0.168.5 and 0.169.0 are equal; in 0.169.1 `int | str` turns "0042" into 42 and strict types accept text.

## Tests

Five tests read the recorded runs: equal versions, unions, strict types, unchanged containers and JSON bodies, and unchanged ordinary types.

## Limitations

- Single values and Pydantic 2.14.4 only.
- Custom validators and `convert_underscores` were not tested.
- The recorded results describe these versions; later patches can change them again.
