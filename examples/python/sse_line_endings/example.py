"""Feed status-update events with unusual line breaks to both readers. Author: Sandeep Belgavi."""
import json

from sse import decode_all, frame, lines_like_splitlines, lines_per_spec

TEXTS = {
    'U+2028 line separator': 'Return label for CASE-1042 second line',
    'U+2029 paragraph separator': 'Refund approved Geetha will email the label',
    'U+0085 next line': 'next\x85line',
    'U+000B vertical tab': 'shelf\x0bB-12',
    'U+001E record separator': 'part\x1epart',
    'escaped LF inside JSON': 'line one\nline two',
    'plain ASCII': 'nothing unusual',
}


def main():
    out = {'unicode_breaks_split_by_str_splitlines': [f'U+{c:04X}' for c in range(0x110000)
                                                     if len(f'a{chr(c)}b'.splitlines()) == 2][:12]}
    for label, text in TEXTS.items():
        payload = {'kind': 'status-update', 'taskId': 'CASE-1042', 'text': text}
        raw = frame(payload)
        row = {'break_sent_raw': any(ch in raw.decode('utf-8') for ch in text if ord(ch) in (0x85, 0x2028, 0x2029))}
        for name, reader in (('splitlines_reader', lines_like_splitlines), ('spec_reader', lines_per_spec)):
            seen = {r for size in (0, 7, 1) for r in decode_all(reader, raw, size)}
            row[name] = ' / '.join(sorted(seen))  # same result for the whole body, 7-byte and 1-byte chunks
        row['splitlines_reader_with_ensure_ascii'] = ' / '.join(sorted(set(decode_all(lines_like_splitlines, frame(payload, ensure_ascii=True), 7))))
        out[label] = row
    # CRLF split across a chunk boundary: the CR ends one chunk and its LF starts the next.
    crlf = frame({'text': 'crlf'}, newline='\r\n')
    cut = crlf.index(b'\r') + 1
    out['crlf_split_across_chunks'] = {
        'spec_reader_events': len(decode_all(lines_per_spec, crlf, 0)),
        'spec_reader_lines': list(lines_per_spec([crlf[:cut], crlf[cut:]])),
    }
    return out


if __name__ == '__main__':
    print(json.dumps(main(), indent=2, ensure_ascii=True))
