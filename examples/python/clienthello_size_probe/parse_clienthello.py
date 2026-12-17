"""Decode a captured TLS ClientHello record and report its size, key shares and TCP segments needed.
Author: Sandeep Belgavi. Input: captured_clienthellos.json (recorded by clienthello.js on 127.0.0.1)."""
import argparse, json
from pathlib import Path

GROUPS = {0x001d: 'X25519', 0x0017: 'secp256r1', 0x0018: 'secp384r1', 0x0019: 'secp521r1', 0x001e: 'X448',
          0x11ec: 'X25519MLKEM768', 0x11eb: 'SecP256r1MLKEM768', 0x11ed: 'SecP384r1MLKEM1024', 0x0100: 'ffdhe2048', 0x0101: 'ffdhe3072'}


def parse(record):
    if record[0] != 22 or record[5] != 1:
        raise ValueError('not a TLS handshake record holding a ClientHello')
    rec_len = int.from_bytes(record[3:5], 'big')
    hs = record[5:5 + rec_len]
    p = 4 + 2 + 32
    p += 1 + hs[p]
    p += 2 + int.from_bytes(hs[p:p + 2], 'big')
    p += 1 + hs[p]
    end = p + 2 + int.from_bytes(hs[p:p + 2], 'big')
    p += 2
    shares, groups, sni = [], [], None
    while p < end:
        etype, elen = int.from_bytes(hs[p:p + 2], 'big'), int.from_bytes(hs[p + 2:p + 4], 'big')
        body = hs[p + 4:p + 4 + elen]
        if etype == 51:
            q = 2
            while q < len(body):
                g, l = int.from_bytes(body[q:q + 2], 'big'), int.from_bytes(body[q + 2:q + 4], 'big')
                shares.append((GROUPS.get(g, hex(g)), l))
                q += 4 + l
        elif etype == 10:
            groups = [GROUPS.get(int.from_bytes(body[i:i + 2], 'big'), hex(int.from_bytes(body[i:i + 2], 'big'))) for i in range(2, len(body), 2)]
        elif etype == 0:
            sni = body[5:].decode('ascii')
        p += 4 + elen
    return {'record_bytes': 5 + rec_len, 'key_shares': shares, 'supported_groups': groups, 'sni': sni,
            'sni_offset': record.find(sni.encode()) if sni else None}


def segments(nbytes, mss=1460):
    return -(-nbytes // mss)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--mss', type=int, default=1460)
    a = ap.parse_args()
    data = json.loads((Path(__file__).parent / 'captured_clienthellos.json').read_text(encoding='utf-8'))
    for name, hexstr in data['records'].items():
        r = parse(bytes.fromhex(hexstr))
        print(f"{name:20} {r['record_bytes']:5} bytes, {segments(r['record_bytes'], a.mss)} segment(s) at MSS {a.mss}, shares {r['key_shares']}")


if __name__ == '__main__':
    main()
