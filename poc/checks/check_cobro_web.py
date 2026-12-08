"""Drive Cobro's real HTTP handler in-process (no socket) after a refresh to 2026-11-09.

Usage: python -X utf8 poc/checks/check_cobro_web.py [--state poc/state/cobro_web.sqlite]
Checks: note follows the stable id after refresh (ticket 9/11), orphan note visible as alert, status stamped.
"""
from io import BytesIO
import json
from pathlib import Path
import sys
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / 'lab/cobro'), str(REPO / 'lab')]
import app  # noqa: E402
from storage import State  # noqa: E402


def call(state, method, path, body=None):
    h = app.Handler.__new__(app.Handler)
    raw = json.dumps(body or {}).encode()
    h.server, h.path, h.command = SimpleNamespace(state=state), path, method
    h.request_version, h.requestline, h.client_address = 'HTTP/1.1', f'{method} {path}', ('127.0.0.1', 0)
    h.rfile, h.wfile, h.headers = BytesIO(raw), BytesIO(), {'Content-Length': str(len(raw))}
    h.do_GET() if method == 'GET' else h.do_POST()
    head, _, payload = h.wfile.getvalue().partition(b'\r\n\r\n')
    return int(head.split()[1]), payload.decode('utf-8')


def main():
    path = Path(sys.argv[sys.argv.index('--state') + 1]) if '--state' in sys.argv else REPO / 'poc/state/cobro_web.sqlite'
    for p in path.parent.glob(path.name + '*'):
        p.unlink()
    state = State(path, REPO / 'lab')
    ok = True
    try:
        print('status 2/11', call(state, 'GET', '/api/status'))
        print('refresh', call(state, 'POST', '/api/refresh', {'as_of': '2026-11-09'}))
        code, status = call(state, 'GET', '/api/status')
        status = json.loads(status)
        print('status 9/11', status)
        book = state.book()
        cid = app.note_target(book, {'customer_id': 'customer-9de28e9cff9c'})[0]
        code, c = call(state, 'GET', f'/api/customers/{cid}')
        notes = [n['id'] for n in json.loads(c)['notes']]
        print('customer', cid, code, 'notes', notes)
        _, page = call(state, 'GET', f'/customers/{cid}')
        _, home = call(state, 'GET', '/?broker=alder')
        checks = {'NOTE-101 and NOTE-105 on the customer after refresh': {'NOTE-101', 'NOTE-105'} <= set(notes),
                  'status carries rule_version': bool(status.get('rule_version')),
                  'NOTE-103 listed as without customer': status.get('notes_without_customer') == ['NOTE-103'],
                  'alert strip on customer page': 'role="alert"' in page and 'NOTE-103' in page,
                  'alert strip on home page': 'role="alert"' in home and 'NOTE-103' in home}
        for name, passed in checks.items():
            print('OK  ' if passed else 'FAIL', name)
            ok &= passed
    finally:
        state.db.close()
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
