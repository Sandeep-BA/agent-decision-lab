"""HTTP/2 GOAWAY scenario with the h2 library (no network). Author: Sandeep Belgavi."""
import json, h2, h2.connection, h2.config, h2.events, h2.errors
client = h2.connection.H2Connection(h2.config.H2Configuration(client_side=True))
server = h2.connection.H2Connection(h2.config.H2Configuration(client_side=False))
client.initiate_connection(); server.initiate_connection()
server.receive_data(client.data_to_send()); client.receive_data(server.data_to_send())
ids = []
for n in range(4):
    sid = client.get_next_available_stream_id(); ids.append(sid)
    client.send_headers(sid, [(':method', 'POST'), (':path', '/orders/refund'), (':scheme', 'https'), (':authority', 'books.example')], end_stream=True)
# The server has read all four HEADERS frames but decides to stop after stream 3 (graceful shutdown).
seen = [e.stream_id for e in server.receive_data(client.data_to_send()) if isinstance(e, h2.events.RequestReceived)]
server.close_connection(error_code=h2.errors.ErrorCodes.NO_ERROR, last_stream_id=3)
events = client.receive_data(server.data_to_send())
term = [e for e in events if isinstance(e, h2.events.ConnectionTerminated)][0]
classified = {sid: ('not processed: safe to retry on a new connection' if sid > term.last_stream_id else 'may have been processed: retry only if idempotent or deduplicated') for sid in ids}
new_stream_refused = None
try:
    client.send_headers(client.get_next_available_stream_id(), [(':method', 'GET'), (':path', '/'), (':scheme', 'https'), (':authority', 'books.example')], end_stream=True)
    new_stream_refused = False
except Exception as e:
    new_stream_refused = type(e).__name__
RESULT = ({'h2': h2.__version__, 'client_stream_ids': ids, 'server_saw': seen, 'goaway_last_stream_id': term.last_stream_id,
                  'error_code': str(term.error_code), 'classification': classified, 'new_stream_after_goaway': new_stream_refused})
if __name__ == '__main__':
    print(json.dumps(RESULT, indent=1))
