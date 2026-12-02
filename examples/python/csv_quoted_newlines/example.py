"""Count and cut a 20,000-record CSV with quoted newlines. Author: Sandeep Belgavi."""
import csv
import json
import tempfile
from pathlib import Path

from csvsplit import by_bytes_at_record_boundaries, by_bytes_resync_at_lf, by_lines, generate


def main():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'orders.csv'
        multi = generate(path)
        data = path.read_bytes()
        with open(path, newline='', encoding='utf-8') as f:
            good = list(csv.reader(f))[1:]
        with open(path, encoding='utf-8') as f:  # newline not set: universal newlines rewrite \r\n
            wrong = list(csv.reader(f))[1:]
    return {
        'records': len(good), 'records_with_multiline_note': multi,
        'physical_lines_like_wc_l': data.count(b'\n'),
        'split_by_lines': {str(n): by_lines(data, n) for n in (5000, 1000, 250, 100)},
        'byte_ranges_resync_at_next_lf': {str(w): by_bytes_resync_at_lf(data, w) for w in (4, 16, 64)},
        'byte_ranges_at_record_boundaries': {str(w): by_bytes_at_record_boundaries(data, w) for w in (4, 16, 64)},
        'csv_reader_newline_empty': {'rows': len(good), 'notes_keeping_crlf': sum('\r\n' in r[3] for r in good)},
        'csv_reader_newline_default': {'rows': len(wrong), 'notes_keeping_crlf': sum('\r\n' in r[3] for r in wrong)},
    }


if __name__ == '__main__':
    print(json.dumps(main(), indent=2))
