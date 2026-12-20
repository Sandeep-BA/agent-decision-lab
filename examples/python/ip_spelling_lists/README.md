# ip_spelling_lists

**Author: Sandeep Belgavi**

Companion to the guide *Normalize IP Spellings for Block Lists, Keep Allow Lists Exact* on aicassindra.com
(https://aicassindra.com/blogs/llm_security/pydantic_ai_2_83_ip_spellings_block_allow_lists.html).

`lists.py` is a small standard library version of the rule: block lists compare addresses, allow lists compare the reviewed text, unusual spellings are refused, and the resolved addresses are checked last. `measure.py` asks the installed Pydantic AI release the same questions through a private helper.

Files: lists.py, test_lists.py, measure.py, expected_output.txt, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer. `lists.py` and its tests need the standard library only. `measure.py` was recorded with pydantic-ai-slim 2.82.0 and 2.83.0 on Windows 11.

## Run

```
python lists.py
python -m unittest -v
python -m pip install -r requirements.txt
python measure.py
python -m pip install pydantic-ai-slim==2.82.0
python measure.py
```

## Expected output

```
127.0.0.1                 key 127.0.0.1                 text match True   blocked True
127.1                     key 127.0.0.1                 text match False  blocked True
2130706433                key 127.0.0.1                 text match False  blocked True
0x7f.0.0.1                key 127.0.0.1                 text match False  blocked True
0177.0.0.1                key 127.0.0.1                 text match False  blocked True
[::ffff:127.0.0.1]        key 127.0.0.1                 text match False  blocked True
[0:0:0:0:0:0:0:1]         key ::1                       text match False  blocked True
covers.bookstore.example  key covers.bookstore.example  text match False  blocked False

010.0.0.1 read with octal parts   8.0.0.1
010.0.0.1 read with decimal parts 10.0.0.1

covers.bookstore.example  connect to 93.184.215.14
covers.bookstore.example  refused: resolves to 10.0.0.8
010.0.0.1                 refused: unusual spelling of an address
other.example             refused: not on the allow list

pydantic-ai-slim 2.82.0 on Windows
host in the URL        blocked_domains                       allowed_domains   (both lists: 127.0.0.1)
127.0.0.1              blocked                               fetched
127.1                  passed the list, then no DNS answer   not on allow list
2130706433             passed the list, then no DNS answer   not on allow list
0x7f.0.0.1             passed the list, then no DNS answer   not on allow list
0177.0.0.1             passed the list, then no DNS answer   not on allow list
[::ffff:127.0.0.1]     passed the list, then RequestError    not on allow list
[::ffff:7f00:1]        passed the list, then RequestError    not on allow list
localhost              fetched                               not on allow list
allow_local=False, [::ffff:127.0.0.1], list does not name it: refused by the private address check

pydantic-ai-slim 2.83.0 on Windows
host in the URL        blocked_domains                       allowed_domains   (both lists: 127.0.0.1)
127.0.0.1              blocked                               fetched
127.1                  blocked                               not on allow list
2130706433             blocked                               not on allow list
0x7f.0.0.1             blocked                               not on allow list
0177.0.0.1             blocked                               not on allow list
[::ffff:127.0.0.1]     blocked                               not on allow list
[::ffff:7f00:1]        blocked                               not on allow list
localhost              fetched                               not on allow list
allow_local=False, [::ffff:127.0.0.1], list does not name it: refused by the private address check
```

## Tests

Eight tests: every spelling is blocked by one entry, the allow list accepts only the reviewed text, the parser agrees with the C library, malformed input, two readings of a leading zero, and names that resolve to internal addresses.

## Limitations

- The Windows resolver does not accept the short IPv4 spellings, so 2.82.0 let them past the list here but did not reach the server. Other resolvers accept them.
- `measure.py` imports a private module that can change in any release.
- `check` takes resolved addresses as input; the caller must connect to the address that was checked.
- IPv6 forms that embed an IPv4 address in other ways, such as NAT64, are not unpacked by `lists.py`.
