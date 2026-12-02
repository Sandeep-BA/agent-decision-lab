"""Two Server-Sent Events readers: one ends lines like str.splitlines, one only at CR, LF and CRLF.
Author: Sandeep Belgavi.

The SSE specification ends a line only at CRLF, LF or CR. str.splitlines() (and httpx's
aiter_lines()) also split at U+2028, U+2029, U+0085, VT, FF and the file/group/record
separators, so a JSON payload sent with ensure_ascii=False and one of those characters raw in a
string is cut in two and no longer parses.
"""
import codecs
import json
import re

SSE_LINE_END = re.compile(r'\r\n|\r|\n')


def lines_like_splitlines(chunks):
    """What a reader built on str.splitlines() yields: decode, buffer, split on every Unicode break."""
    dec = codecs.getincrementaldecoder('utf-8')()
    buf = ''
    for chunk in chunks:
        buf += dec.decode(chunk)
        parts = buf.splitlines(keepends=True)
        buf = parts.pop() if parts and not parts[-1].endswith(('\n', '\r')) else ''
        for p in parts:
            yield p.splitlines()[0] if p.splitlines() else ''
    buf += dec.decode(b'', final=True)
    if buf:
        yield buf


def lines_per_spec(chunks):
    """Lines ended only by CRLF, LF or CR. A trailing CR is held back: the next chunk may start with LF."""
    dec = codecs.getincrementaldecoder('utf-8')()
    pending, held_cr = '', False
    for chunk in chunks:
        text = dec.decode(chunk)
        if held_cr:
            text = '\r' + text
        held_cr = text.endswith('\r')
        if held_cr:
            text = text[:-1]
        *done, rest = SSE_LINE_END.split(text)
        if done:
            done[0] = pending + done[0]
            pending = ''
            yield from done
        pending += rest
    if held_cr or pending:
        yield pending


def events(lines):
    """Dispatch (event, data) on each blank line; data lines are joined with LF, per the spec."""
    name, data = 'message', []
    for line in lines:
        if line == '':
            if data:
                yield name, '\n'.join(data)
            name, data = 'message', []
        elif line.startswith(':'):
            continue
        else:
            field, _, value = line.partition(':')
            value = value[1:] if value.startswith(' ') else value
            if field == 'data':
                data.append(value)
            elif field == 'event':
                name = value


def frame(payload, ensure_ascii=False, newline='\n'):
    return ('data: ' + json.dumps(payload, ensure_ascii=ensure_ascii) + newline + newline).encode('utf-8')


def chunked(body, size):
    return [body[i:i + size] for i in range(0, len(body), size)] if size else [body]


def decode_all(reader, body, size):
    """Parse every event; return a list of 'ok' or the JSON error for each."""
    out = []
    for _, data in events(reader(chunked(body, size))):
        try:
            json.loads(data)
            out.append('ok')
        except json.JSONDecodeError as e:
            out.append(f'json_error: {e.msg}')
    return out
