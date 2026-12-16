# ambiguous_path_check

**Author: Sandeep Belgavi**

Companion to the guide *Quarkus 3.40.2.1 Rejects Ambiguous Paths: Matrix Parameters, Dot Segments, Encoding* on aicassindra.com
(https://aicassindra.com/blogs/security/quarkus_ambiguous_paths_matrix_parameters.html).

`ambiguous_path.py` is a Python port of the decision that Quarkus 3.40.2.1 and 3.33.5.1 apply before authentication
(`HttpSecurityUtils.isAmbiguousPath`, pull request 59370). It was written from the published Java source, not copied.
A path is rejected when:

- it has a literal `;` and an encoded slash (`%2F`, any case);
- stripping matrix parameters and then decoding to a fixed point gives a `.` or `..` segment, a backslash or a NUL; or
- decoding first and stripping second does (this catches `%3B`).

Use it as a pre-routing filter in front of any service, or to estimate how many requests in an access log would get a 400.

Files: ambiguous_path.py, test_ambiguous_path.py, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. No network or credentials.

## Run

```
python ambiguous_path.py
python ambiguous_path.py "/admin/..;/public" "/files/a%2Fb"
python -m unittest -v
```

## Expected output

```
{
 "/api/users/..;/orders": "reject 400",
 "/files/a%2Fb": "allow",
 "/api/admin/..%3B/public": "reject 400"
}
```

## Tests

Five tests, all passing on Python 3.13.5: the 17 rejected and 13 allowed paths of the upstream `AmbiguousPathTest`,
the 4 positive and 5 negative encoded-semicolon cases, and a check that a UTF-8 character such as U+012E is never
truncated to a dot.

## Limitations

- This ports the ambiguity check only. Quarkus also matches path policies on the stripped, matrix and decoded-slash
  forms of a request; that part is framework configuration and is not reproduced here.
- The input must already be the path as the server sees it, without the query string.
- Behaviour follows the 3.40.2.1 source. Later Quarkus releases may change the rules; re-run the upstream tests then.
