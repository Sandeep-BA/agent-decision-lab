# bytebuffer_modes

**Author: Sandeep Belgavi**

Companion to the guide *Java ByteBuffer Position, Limit and flip: The Read-Write Mode Bugs* on aicassindra.com
(https://aicassindra.com/blogs/java/java_bytebuffer_flip_position_limit.html).

`ByteBufferProbe.java` prints `position` and `limit` through put, flip, partial writes, clear, compact and rewind on JDK 23; `measured_probe.txt` is its output. `model.py` is the byte-level model behind the interactive lab: a reader that receives the stream `CASE-1502 ok;CASE-1503 ok;CASE-1504 ok;` in chunks and a writer that sends `CASE-1501 refund approved` through a channel that accepts at most N bytes per call. `ReaderSim.java` runs the same reader and writer on a real `ByteBuffer`, and the test compares the two.

All data is synthetic. No secrets are needed; `.env.example` holds no credentials.

Files: ByteBufferProbe.java, measured_probe.txt, ReaderSim.java, model.py, vectors.json, test_model.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

JDK 11 or newer for the two Java files (single-file launch, no build). Python 3.10 or newer, standard library only, for the model and tests.

## Run

```
java ByteBufferProbe.java
python model.py
JAVA=/path/to/java python -m unittest -v
python model.py --vectors > vectors.json
```

## Expected output

See `expected_output.txt`: compact keeps the partial record and parses all three; clear corrupts them; a missing flip sends seven zero bytes; a single write sends 10 of 25 bytes; an 8-byte buffer cannot hold a 12-byte record and stalls.

## Tests

Nine tests: the five headline behaviours, every compact run with room for a record, `vectors.json` is current, invalid input, and agreement with a real ByteBuffer on 8 configurations (skipped if no `java` is found).

## Limitations

- Heap buffers only; direct buffers, byte order and views are not modelled.
- The channel is simulated; no socket is opened. A real channel can return 0 bytes, which the loop handles but the model never produces.
- The reader treats `;` as a record end and does not handle a record split across a full buffer.
