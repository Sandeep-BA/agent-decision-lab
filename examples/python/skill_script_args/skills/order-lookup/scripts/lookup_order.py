"""Skill script written for structured arguments. Author: Sandeep Belgavi.
Exit 0 with the order status; exit 2 on any argument it does not expect. Synthetic orders only.
"""
import argparse, json, re, sys

ORDERS = {'BK-1001': 'shipped', 'BK-1002': 'returned', 'BK-1003': 'refund pending'}


def order_id(value):
    if not re.fullmatch(r'BK-\d{4}', value):
        raise argparse.ArgumentTypeError('order id must look like BK-1234')
    return value


def main(argv=None):
    p = argparse.ArgumentParser(prog='lookup_order.py', allow_abbrev=False)
    p.add_argument('--order-id', required=True, type=order_id)
    p.add_argument('--format', choices=('text', 'json'), default='text')
    a = p.parse_args(argv)  # positionals are not declared, so any positional is an error
    status = ORDERS.get(a.order_id, 'not found')
    print(json.dumps({'order': a.order_id, 'status': status}) if a.format == 'json' else f'{a.order_id}: {status}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
