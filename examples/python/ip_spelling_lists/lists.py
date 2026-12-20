"""Block lists compare addresses; allow lists compare the text somebody reviewed. Standard library only.

Author: Sandeep Belgavi. usage: python lists.py
"""
from __future__ import annotations

import ipaddress
import re

PART = re.compile(r'0[xX][0-9a-fA-F]+|[0-9]+')


def loose_ipv4(host: str, *, octal: bool = True) -> str | None:
    """Read one to four decimal, octal or hex parts the way inet_aton does; octal=False reads 010 as ten."""
    parts = host.split('.')
    if not 1 <= len(parts) <= 4 or not all(PART.fullmatch(p) for p in parts):
        return None
    try:
        nums = [int(p, 16) if p[:2].lower() == '0x' else int(p, 8) if octal and len(p) > 1 and p[0] == '0' else int(p)
                for p in parts]
    except ValueError:  # 08 and 09 are not octal
        return None
    if any(n > 255 for n in nums[:-1]) or nums[-1] >= 256 ** (5 - len(nums)):
        return None
    value = nums[-1] + sum(n << (24 - 8 * i) for i, n in enumerate(nums[:-1]))
    return str(ipaddress.IPv4Address(value))


def address_key(host: str) -> str:
    """One key for every spelling of an address. A host name comes back lower-cased."""
    host = host.strip('[]').lower().rstrip('.')
    if ':' in host:
        try:
            ip = ipaddress.IPv6Address(host.partition('%')[0])
        except ValueError:
            return host
        return str(ip.ipv4_mapped or ip)
    return loose_ipv4(host) or host


def plain_key(host: str) -> str:
    return host.strip('[]').lower().rstrip('.')


def blocked(host: str, entries: list[str]) -> bool:
    return address_key(host) in {address_key(e) for e in entries}


def allowed(host: str, entries: list[str]) -> bool:
    return plain_key(host) in {plain_key(e) for e in entries}


def odd_spelling(host: str) -> bool:
    """An address written in any form but its usual one. Refuse these before any list is read."""
    plain, key = plain_key(host), address_key(host)
    try:
        ipaddress.ip_address(key)
    except ValueError:
        return False
    return plain != key


def check(host: str, *, block: list[str], allow: list[str] | None, resolved: list[str]) -> str:
    """The order that holds: spelling, block list, allow list, then the addresses the name resolved to."""
    if odd_spelling(host):
        return 'refused: unusual spelling of an address'
    if blocked(host, block):
        return 'refused: on the block list'
    if allow is not None and not allowed(host, allow):
        return 'refused: not on the allow list'
    for address in resolved:
        ip = ipaddress.ip_address(address)
        if blocked(address, block) or not ip.is_global:
            return f'refused: resolves to {address}'
    return 'connect to ' + resolved[0]


if __name__ == '__main__':
    for host in ['127.0.0.1', '127.1', '2130706433', '0x7f.0.0.1', '0177.0.0.1', '[::ffff:127.0.0.1]', '[0:0:0:0:0:0:0:1]',
                 'covers.bookstore.example']:
        print(f"{host:<25} key {address_key(host):<25} text match {str(plain_key(host) == '127.0.0.1'):<6}"
              f" blocked {blocked(host, ['127.0.0.1', '::1'])}")
    print()
    print('010.0.0.1 read with octal parts  ', loose_ipv4('010.0.0.1'))
    print('010.0.0.1 read with decimal parts', loose_ipv4('010.0.0.1', octal=False))
    print()
    for host, resolved in [('covers.bookstore.example', ['93.184.215.14']), ('covers.bookstore.example', ['10.0.0.8']),
                           ('010.0.0.1', ['8.0.0.1']), ('other.example', ['93.184.215.14'])]:
        print(f'{host:<25} {check(host, block=["169.254.169.254"], allow=["covers.bookstore.example"], resolved=resolved)}')
