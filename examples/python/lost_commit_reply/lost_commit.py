"""What does a retry do when the reply to COMMIT is lost? Author: Sandeep Belgavi.

Needs a disposable PostgreSQL database in DATABASE_URL (host, port, user, dbname keywords). A small TCP proxy sits
between psycopg and the server and cuts one connection at a chosen moment around COMMIT.
"""
import os
import socket
import threading
import time
import uuid

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

URL = os.environ.get('DATABASE_URL', '')


class Proxy:
    """Cuts the first connection that sends COMMIT.

    before: the COMMIT never reaches the server and the server side is closed too.
    reply:  the server commits, its answer is thrown away.
    slow:   the COMMIT never reaches the server, and the server does not notice the break for hold seconds.
    """

    def __init__(self, mode, hold=0.8):
        info = conninfo_to_dict(URL)
        self.target = (info.get('host', '127.0.0.1'), int(info.get('port', 5432)))
        self.mode, self.hold, self.armed = mode, hold, True
        self.listener = socket.create_server(('127.0.0.1', 0))
        self.url = make_conninfo(URL, host='127.0.0.1', port=self.listener.getsockname()[1], sslmode='disable', gssencmode='disable')
        threading.Thread(target=self.accept, daemon=True).start()

    def accept(self):
        while True:
            try:
                client, _ = self.listener.accept()
            except OSError:
                return
            server = socket.create_connection(self.target)
            state = {'cut': False}
            threading.Thread(target=self.up, args=(client, server, state), daemon=True).start()
            threading.Thread(target=self.down, args=(client, server, state), daemon=True).start()

    def up(self, client, server, state):
        try:
            while data := client.recv(65536):
                if self.armed and data.endswith(b'COMMIT\x00'):
                    self.armed = False
                    state['cut'] = True
                    if self.mode == 'reply':
                        server.sendall(data)      # down() waits for the answer, then drops it
                        return
                    client.close()
                    if self.mode == 'slow':
                        time.sleep(self.hold)
                    server.close()
                    return
                server.sendall(data)
            server.close()
        except OSError:
            pass

    def down(self, client, server, state):
        try:
            while data := server.recv(65536):
                if state['cut']:
                    client.close()
                    server.close()
                    return
                client.sendall(data)
            client.close()
        except OSError:
            pass

    def close(self):
        self.listener.close()


def setup():
    with psycopg.connect(URL, autocommit=True) as c:
        c.execute('drop schema if exists refund_lab cascade')
        c.execute('create schema refund_lab')
        c.execute('create table refund_lab.refund(id int generated always as identity primary key, request uuid, case_id text, cents int)')
        c.execute('create unique index on refund_lab.refund(request)')


def naive(url, attempts=3):
    for _ in range(attempts):
        try:
            with psycopg.connect(url) as c:
                c.execute("insert into refund_lab.refund(case_id, cents) values ('CASE-9420', 1250)")
            return 'ok'
        except psycopg.OperationalError:
            continue
    return 'failed'


def with_request_id(url, attempts=3):
    request = uuid.uuid4()
    for _ in range(attempts):
        try:
            with psycopg.connect(url) as c:
                cur = c.execute("insert into refund_lab.refund(request, case_id, cents) values (%s, 'CASE-9420', 1250) "
                                'on conflict (request) do nothing', (request,))
                inserted = cur.rowcount
            return 'ok, new row' if inserted else 'ok, row was already there'
        except psycopg.OperationalError:
            continue
    return 'failed'


def ask_status(url, xid, deadline=5.0):
    """committed, aborted, or unknown when the server still runs the transaction or forgot it."""
    seen, end = [], time.monotonic() + deadline
    while time.monotonic() < end:
        with psycopg.connect(url, autocommit=True) as c:
            status = c.execute('select pg_xact_status(%s::xid8)', (xid,)).fetchone()[0]
        if not seen or seen[-1] != status:
            seen.append(status)
        if status in ('committed', 'aborted'):
            return status, seen
        time.sleep(0.05)
    return 'unknown', seen


def with_status(url, attempts=3):
    log = []
    for _ in range(attempts):
        xid = None
        try:
            with psycopg.connect(url) as c:
                c.execute("insert into refund_lab.refund(case_id, cents) values ('CASE-9420', 1250)")
                xid = c.execute('select pg_current_xact_id()::text').fetchone()[0]
            return 'ok' + (' after ' + ' then '.join(log) if log else '')
        except psycopg.OperationalError:
            if xid is None:
                continue          # the break came before COMMIT, nothing can have been committed
            status, seen = ask_status(url, xid)
            log += seen
            if status == 'committed':
                return 'ok, server says ' + ' then '.join(log)
            if status == 'unknown':
                return 'unknown, needs a person'
    return 'failed'


def status_once_then_retry(url):
    """Wrong on purpose: treats everything except committed as not committed."""
    try:
        with psycopg.connect(url) as c:
            c.execute("insert into refund_lab.refund(case_id, cents) values ('CASE-9420', 1250)")
            xid = c.execute('select pg_current_xact_id()::text').fetchone()[0]
    except psycopg.OperationalError:
        with psycopg.connect(url, autocommit=True) as c:
            return 'first answer: ' + str(c.execute('select pg_xact_status(%s::xid8)', (xid,)).fetchone()[0])
    return 'ok'


def trial(strategy, mode):
    setup()
    proxy = Proxy(mode)
    try:
        result = strategy(proxy.url)
    finally:
        proxy.close()
    with psycopg.connect(URL) as c:
        return c.execute('select count(*) from refund_lab.refund').fetchone()[0], result


def main():
    with psycopg.connect(URL) as c:
        print('PostgreSQL', c.execute('show server_version').fetchone()[0], 'psycopg', psycopg.__version__)
    for strategy in (naive, with_request_id, with_status):
        for mode in ('before', 'reply', 'slow'):
            rows, result = trial(strategy, mode)
            print(f'{strategy.__name__:16}{mode:8}rows {rows}  {result}')
    print('one status call, server slow to notice:', trial(status_once_then_retry, 'slow')[1])


if __name__ == '__main__':
    main()
