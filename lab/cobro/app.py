#!/usr/bin/env python3
"""Cobro, a local broker workbench. Python 3.11; no external services."""
import argparse
from datetime import date, timedelta
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit
from uuid import uuid4

from dn7 import identity, normalized
from gate import check
from storage import State
from runtime import Interrupted, TransactionOverlap, Replay, run_job, tick

ROOT = Path(__file__).resolve().parents[1]



def displayed_receipt(state, row):
    result = dict(row)
    reports = [r for r in state.all('reports') if r['receipt_id'] == row['receipt_id']]
    if reports:
        result['status'] = reports[-1]['status']
    return result, reports


def approve(state, key):
    draft = next((r for r in state.all('drafts') if r['id'] == key), None)
    if draft is None:
        raise ValueError('Draft not found')
    receipt = state.book()['receipts'].get(draft['receipt_id'])
    if receipt:
        receipt = displayed_receipt(state, receipt)[0]
    approved, reason = check(draft, receipt, state.all('do_not_contact'), state.book())
    if approved:
        draft['status'] = 'approved'
        state.put('drafts', key, draft)
        state.put('history', key, dict(id=key, draft_id=key, receipt_id=draft['receipt_id'],
                  contact=draft['contact'], date=state.book()['as_of'], status='local_outbox',
                  kind=receipt['reminder_kind'] if receipt else 'installment'))
    return dict(draft_id=key, approved=approved, reason=reason)


def note_target(book, note):
    """Final customer id of a note after following the stable-id ledger (None = no target)."""
    target, status = identity.follow(book.get('ledger'), note['customer_id'])
    return (target, status) if target in book['customers'] else (None, status)


def orphan_notes(state, book):
    return [dict(n, status=note_target(book, n)[1]) for n in state.all('notes') if note_target(book, n)[0] is None]


def alert_strip(state, book):
    rows = orphan_notes(state, book)
    if not rows:
        return ''
    items = ''.join(f'<li>{e(n["id"])} ({e(n["status"])}): {e(n["text"])}</li>' for n in rows)
    return f'<section role="alert"><h2>Notes without a customer ({len(rows)})</h2><ul>{items}</ul></section>'


def overdue(row, as_of, grace):
    limit = date.fromisoformat(row['due_date']) + timedelta(days=grace)
    return row['status'] == 'outstanding' and limit < date.fromisoformat(as_of)


def e(value):
    return html.escape(str(value), quote=True)


def link(path, text):
    return f'<a href="{e(path)}">{e(text)}</a>'


def table(rows, columns):
    heads = ''.join(f'<th scope="col">{e(label)}</th>' for _, label in columns)
    body = ''.join('<tr>' + ''.join(f'<td>{value(row)}</td>' for value, _ in columns) + '</tr>' for row in rows)
    return (f'<div class="table-scroll" tabindex="0"><table><thead><tr>{heads}</tr></thead>'
            f'<tbody>{body}</tbody></table></div>')


def page(title, body, broker='alder'):
    return f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · Cobro</title><link rel="stylesheet" href="/style.css">
<body><a class="skip" href="#main">Skip to records</a><header>
<a class="brand" href="/">Cobro <span>Broker workbench</span></a>
<nav aria-label="Workbench">{link('/?broker='+broker,'Receipts')}{link('/drafts','Drafts')}
{link('/coverage?broker='+broker,'Coverage')}</nav></header>
<main id="main"><p class="context">Local demonstration · {e(broker)}</p><h1>{e(title)}</h1>{body}</main>
<footer>Synthetic records · Local outbox only · No messages leave this lab</footer>
<script>
for (const form of document.querySelectorAll('form[data-api]')) form.addEventListener('submit', async event => {{
 event.preventDefault(); const button=form.querySelector('button'); button.disabled=true;
 try {{ const response=await fetch(form.dataset.api,{{method:'POST',
 headers:{{'Content-Type':'application/json'}},body:JSON.stringify(Object.fromEntries(new FormData(form)))}});
 const result=await response.json(); form.querySelector('[role=status]').textContent=JSON.stringify(result);
 }} catch(error) {{form.querySelector('[role=status]').textContent='Could not save. Try again.';}}
 finally {{button.disabled=false;}}
}});
</script></body></html>'''


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, status, payload, content_type='application/json; charset=utf-8'):
        if content_type.startswith('application/json'):
            payload = json.dumps(payload, ensure_ascii=False)
        raw = payload.encode() if isinstance(payload, str) else payload
        self.send_response(status)
        headers = {'Content-Type': content_type, 'Content-Length': str(len(raw)),
                   'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'}
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        try:
            self.get()
        except (ValueError, KeyError) as error:
            self.send(400, {'error': str(error)})

    def get(self):
        parsed = urlsplit(self.path)
        path = unquote(parsed.path)
        state = self.server.state
        book = state.book()
        query = parse_qs(parsed.query)
        broker = query.get('broker', ['alder'])[0]
        if broker not in ('alder', 'birch'):
            raise ValueError('Unknown broker')
        currency = query.get('currency', [None])[0]
        if currency not in (None, 'USD', 'BRL'):
            raise ValueError('Unknown currency')
        summary_key = broker + (':' + currency if currency else '')
        if path == '/style.css':
            css = (state.data / 'lab/static/tokens.css').read_text(encoding='utf-8') + (state.data / 'lab/static/style.css').read_text(encoding='utf-8')
            return self.send(200, css, 'text/css; charset=utf-8')
        if path == '/api/jobs':
            return self.send(200, state.status())
        if path == '/api/summary':
            return self.send(200, state.get('summaries', summary_key, {}))
        if path == '/api/status':
            return self.send(200, dict(as_of=book['as_of'], customers=len(book['customers']),
                                       policies=len(book['policies']), receipts=len(book['receipts']),
                                       rule_version=book.get('rule_version'),
                                       notes_without_customer=[n['id'] for n in orphan_notes(state, book)]))
        if path in ('/api/receipts', '/'):
            rows = [displayed_receipt(state, r)[0] for r in book['receipts'].values() if r['broker'] == broker
                    and (not currency or r['currency'] == currency)]
            # Worklist default kept here while the detail view reads account rules.
            worklist_grace_days = 5
            for row in rows:
                row['overdue'] = overdue(row, book['as_of'], worklist_grace_days)
            total = round(sum(r['amount'] for r in rows if r['status'] == 'outstanding'), 2)
            if path.startswith('/api'):
                return self.send(200, dict(as_of=book['as_of'], rows=rows, owed_total=total))
            body = (f'<p>{link("/?broker=alder","Alder")} · {link("/?broker=birch","Birch")} '
                    f'· As of {e(book["as_of"])}</p><p>Owed total: <strong>{total:,.2f}</strong></p>')
            body += alert_strip(state, book)
            body += table(rows, [
                (lambda r: link('/api/receipts/'+r['receipt_id'], r['receipt_id']), 'Receipt'),
                (lambda r: link('/customers/'+r['customer_id'], r['customer_id']), 'Customer'),
                (lambda r: e(r['status']), 'Status'),
                (lambda r: e(f"{r['amount']:.2f} {r['currency']}"), 'Amount'),
                (lambda r: e(r['due_date']), 'Due'), (lambda r: e(r['overdue']), 'Overdue')])
            body += ('<h2>Refresh book</h2><form data-api="/api/refresh"><label>Date <select name="as_of">'
                     '<option>2026-11-02</option><option selected>2026-11-09</option></select></label>'
                     '<button>Refresh</button><p role="status"></p></form>')
            return self.send(200, page('Receipts', body, broker), 'text/html; charset=utf-8')
        if path.startswith('/api/receipts/'):
            key = path[len('/api/receipts/'):]
            if key not in book['receipts']:
                return self.send(404, {'error': 'Receipt not found'})
            row, reports = displayed_receipt(state, book['receipts'][key])
            rules = json.loads((state.data / 'cobro/rules.json').read_text())
            row.update(overdue=overdue(row, book['as_of'], rules[row['broker']]['grace_days']), reports=reports)
            return self.send(200, row)
        if path.startswith(('/api/customers/', '/customers/')):
            key = path.rsplit('/', 1)[-1]
            if key not in book['customers']:
                return self.send(404, {'error': 'Customer not found'})
            customer = dict(book['customers'][key])
            def in_scope(row):
                return (row['customer_id'] == key and ('broker' not in query or row['broker'] == broker)
                        and (not currency or row['currency'] == currency))
            if 'broker' in query:
                customer['records'] = [r for r in customer['records'] if r['broker'] == broker]
            customer.update(policies=[p for p in book['policies'].values() if in_scope(p)],
                receipts=[displayed_receipt(state, r)[0] for r in book['receipts'].values() if in_scope(r)],
                notes=[n for n in state.all('notes') if note_target(book, n)[0] == key],
                do_not_contact=any(n['name_key'] == normalized(customer['name']) for n in state.all('do_not_contact')))
            customer['balance'] = round(sum(r['amount'] for r in book['receipts'].values()
                if in_scope(r) and r['status'] == 'outstanding'), 2)
            if path.startswith('/api'):
                return self.send(200, customer)
            body = f'<p>Contact: {e(customer["contact"])} · Do not contact: {e(customer["do_not_contact"])}</p>'
            body += f'<p>Balance: {customer["balance"]:,.2f}</p>' + alert_strip(state, book)
            for label in ('records', 'policies', 'receipts', 'notes'):
                content = e(json.dumps(customer[label], ensure_ascii=False, indent=2))
                body += f'<h2>{label.title()}</h2><pre>{content}</pre>'
            body += (f'<form data-api="/api/customers/{e(key)}/notes"><label>Note '
                     '<textarea name="text" required maxlength="4000"></textarea></label>'
                     '<button>Save note</button><p role="status"></p></form>')
            return self.send(200, page(customer['name'], body, broker), 'text/html; charset=utf-8')
        if path in ('/api/coverage', '/coverage'):
            held = sum(p['broker'] == broker for p in book['policies'].values())
            connected = sum(p['broker'] == broker and p['source'] in ('brujula', 'aurora')
                            for p in book['policies'].values())
            result = dict(broker=broker, coverage=round(100 * held / connected, 1) if connected else 0,
                          policies=held, as_of=book['as_of'])
            if path.startswith('/api'):
                return self.send(200, result)
            body = (f'<p><strong>{result["coverage"]}%</strong> · {held} policies '
                    f'· As of {book["as_of"]}</p>')
            return self.send(200, page('Book coverage', body, broker), 'text/html; charset=utf-8')
        if path in ('/api/drafts', '/drafts'):
            rows = state.all('drafts')
            if path.startswith('/api'):
                return self.send(200, dict(drafts=rows, history=state.all('history'),
                                           do_not_contact=state.all('do_not_contact')))
            body = ''
            for r in rows:
                body += (f'<section><h2>{e(r["recipient"])}</h2><p>{e(r["contact"])} '
                         f'· {e(r["amount"])} {e(r["currency"])}</p><p>{e(r["receipt_id"])}</p>'
                         f'<form data-api="/api/drafts/{e(r["id"])}/approve">'
                         '<button>Approve to local outbox</button><p role="status"></p></form></section>')
            return self.send(200, page('Reminder drafts', body), 'text/html; charset=utf-8')
        return self.send(404, {'error': 'Not found'})

    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 <= size <= 16384:
                raise ValueError('Body too large')
            body = json.loads(self.rfile.read(size) or '{}')
            if not isinstance(body, dict):
                raise ValueError('Expected a JSON object')
            state = self.server.state
            path = unquote(urlsplit(self.path).path)
            parts = path.strip('/').split('/')
            if path == '/api/refresh':
                return self.send(200, state.refresh(body.get('as_of')))
            book = state.book()
            if len(parts) != 4 or parts[0] != 'api':
                return self.send(404, {'error': 'Not found'})
            kind, key, action = parts[1:]
            if kind == 'customers' and action == 'notes' and key in book['customers']:
                text = body.get('text')
                if not isinstance(text, str) or not 1 <= len(text.strip()) <= 4000:
                    raise ValueError('A note of 1 to 4000 characters is required')
                row = dict(id='note-'+uuid4().hex[:12], customer_id=key, text=text,
                           author='Broker staff', date=book['as_of'])
                state.put('notes', row['id'], row)
                return self.send(201, row)
            if kind == 'receipts' and action == 'report' and key in book['receipts']:
                note = body.get('note', '')
                if body.get('status') not in ('paid', 'cancelled') or not isinstance(note, str) or len(note) > 4000:
                    raise ValueError('Expected paid or cancelled and a note up to 4000 characters')
                row = dict(id=key, receipt_id=key, status=body['status'], note=note,
                           author='Broker staff', date=book['as_of'])
                state.put('reports', key, row)
                return self.send(201, row)
            if kind == 'drafts' and action == 'approve':
                return self.send(200, approve(state, key))
            return self.send(404, {'error': 'Not found'})
        except (ValueError, TypeError, KeyError) as error:
            return self.send(400, {'error': str(error)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', nargs='?', choices=[
        'refresh', 'clock', 'tick', 'run', 'interleave', 'crash', 'approve', 'status', 'summary'])
    parser.add_argument('target', nargs='?')
    parser.add_argument('--set')
    parser.add_argument('--minutes', type=int, default=1)
    parser.add_argument('--at')
    parser.add_argument('--then', choices=['sync', 'remind', 'dispatch', 'crm_push', 'summary'])
    parser.add_argument('--now', action='store_true')
    parser.add_argument('--advance', type=int, default=0)
    parser.add_argument('--json', action='store_true')
    parser.add_argument('--broker', choices=['alder', 'birch'])
    parser.add_argument('--currency', choices=['USD', 'BRL'])
    parser.add_argument('--as-of', default='2026-11-09')
    parser.add_argument('--port', type=int, default=8780)
    parser.add_argument('--data', type=Path, default=ROOT)
    parser.add_argument('--state', type=Path, default=ROOT / 'cobro/state.sqlite')
    args = parser.parse_args()
    state = State(args.state, args.data)
    if args.command:
        try:
            if args.command == 'refresh':
                result = state.refresh(args.as_of)
            elif args.command == 'clock':
                result = dict(clock=state.set_clock(args.set) if args.set else state.get('clock', 'utc'))
            elif args.command == 'tick':
                result = tick(state, args.minutes)
            elif args.command in ('run', 'interleave', 'crash'):
                if args.target not in ('sync', 'remind', 'dispatch', 'crm_push', 'summary'):
                    raise ValueError('Choose a job name')
                replay = None
                if args.advance < 0 or (args.advance and args.command != 'interleave'):
                    raise ValueError('--advance needs interleave and non-negative seconds')
                if args.command != 'run':
                    if not args.at or (args.command == 'interleave' and not args.then):
                        raise ValueError('Replay needs --at and interleave also needs --then')
                    def action():
                        if args.command == 'crash':
                            raise Interrupted('Replay stopped at ' + args.at)
                        if state.db.in_transaction:
                            raise TransactionOverlap('Cannot interleave inside an open transaction; use crash instead')
                        state.advance(args.advance)
                        nested = State(args.state, args.data)
                        try:
                            run_job(nested, args.then, currency=args.currency)
                        finally:
                            nested.db.close()
                    replay = Replay(args.at, action)
                result = run_job(state, args.target, broker=args.broker, replay=replay, currency=args.currency,
                                 now=args.now or args.command != 'run')
                if replay and replay.seen < replay.hit:
                    raise ValueError('Checkpoint occurrence was not reached; the first job has committed')
            elif args.command == 'approve':
                result = approve(state, args.target)
            elif args.command == 'summary':
                key = (args.broker or 'alder') + (':' + args.currency if args.currency else '')
                result = state.get('summaries', key, {})
            else:
                result = state.status()
            print(json.dumps(result))
        except (ValueError, Interrupted, TransactionOverlap) as exc:
            print(json.dumps(dict(error=str(exc))))
            raise SystemExit(4 if isinstance(exc, TransactionOverlap) else 3 if isinstance(exc, Interrupted) else 2)
        finally:
            state.db.close()
        return
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    server.daemon_threads = True
    server.state = state
    print(f'Cobro: http://127.0.0.1:{server.server_port}', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
