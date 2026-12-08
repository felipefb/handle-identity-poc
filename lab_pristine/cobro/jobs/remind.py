"""Collections clock: one draft per customer in the selected broker's run."""
from hashlib import sha256
from zoneinfo import ZoneInfo

def remind(ctx):
    state, broker = ctx.state, ctx.broker
    book = state.book()
    ctx.checkpoint('remind.after_read')
    today = state.now().astimezone(ZoneInfo(ctx.rules[broker]['timezone'])).date().isoformat()
    # The printed carrier deadline is ready for the collections template.
    customers = {}
    for r in sorted(book['receipts'].values(), key=lambda r: (r['due_date'], r['receipt_id'])):
        if r['broker'] == broker and r['status'] == 'outstanding' and r['amount'] > 0:
            if (r.get('grace_end') or r['due_date']) < today:
                customers.setdefault(r['customer_id'], []).append(r)
    held = 0
    for cid, receipts in sorted(customers.items()):
        notes = [n['text'].lower() for n in state.all('notes') if n['customer_id'] == cid]
        if any('do not chase' in n or 'pause collections' in n for n in notes):
            held += 1
            continue
        r = receipts[0]
        customer = book['customers'][cid]
        policy = book['policies'][r['policy_id']]
        recipient = policy.get('insured_name') or customer['name']
        contacts = [v['email'] for v in customer['records'] if v['name'] == recipient and v['email']]
        if not contacts:
            contacts = [v['email'] for c in book['customers'].values() for v in c['records']
                        if v['name'] == recipient and v['broker'] == broker and v['email']]
        token = f'{ctx.run_id}:{cid}'
        did = 'D-' + sha256(token.encode()).hexdigest()[:12]
        state.put('drafts', did, dict(id=did, receipt_id=r['receipt_id'],
                  receipt_ids=[x['receipt_id'] for x in receipts],
                  broker=broker, customer_id=cid, recipient=recipient, contact=contacts[0] if contacts else '',
                  amount=round(sum(x['amount'] for x in receipts), 2), currency=r['currency'],
                  created_at=state.get('clock', 'utc'), status='pending', message='Late payment reminder'))
        ctx.checkpoint('remind.after_draft')
    # Close the collection history when we detect a carrier payment.
    for payment in state.all('payments'):
        if payment['broker'] == broker:
            prior = state.get('history', payment['receipt_id'], {})
            if prior.get('status') == 'paid':
                continue
            state.put('history', payment['receipt_id'], dict(id=payment['receipt_id'],
                      receipt_id=payment['receipt_id'], amount=payment['amount'], status='paid',
                      paid_on=max(state.now().date().isoformat(), book['as_of'], payment.get('paid_on') or '')))
    state.put('schedule', broker, state.get('clock', 'utc'))
    return dict(drafted=len(customers) - held, held=held)
