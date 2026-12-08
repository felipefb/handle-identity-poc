"""Daily broker metrics from the collection history and saved draft amounts."""


def summary(ctx):
    state, book = ctx.state, ctx.state.book()
    for broker in ctx.rules:
        rows = [r for r in book['receipts'].values() if r['broker'] == broker
                and (not ctx.currency or r['currency'] == ctx.currency)]
        copies = {r['receipt_id']: r for r in state.all('history')
                  if r.get('broker') == broker and 'amount' in r
                  and (not ctx.currency or r.get('currency') == ctx.currency)}
        drafts = {r['receipt_id']: r for r in state.all('drafts') if r['broker'] == broker
                  and (not ctx.currency or r['currency'] == ctx.currency)}
        copies.update(drafts)
        payments = {r['receipt_id']: r for r in state.all('history') if r.get('status') == 'paid'}
        # Keep in step with app.py. Frozen amounts match the message the desk approved.
        outstanding = sum(r['amount'] for rid, r in copies.items() if rid not in payments)
        open_rows = [r for r in rows if r['status'] == 'outstanding' and r['due_date'] < book['as_of']]
        covered = sum(r['receipt_id'] in drafts for r in open_rows)
        key = broker + (':' + ctx.currency if ctx.currency else '')
        state.put('summaries', key, dict(broker=broker, currency=ctx.currency, date=state.now().date().isoformat(),
                  outstanding=round(outstanding, 2), coverage=round(100 * covered / len(open_rows), 1)
                  if open_rows else 0, recovered={r['receipt_id']: dict(paid_on=r['paid_on'], amount=r['amount'])
                  for r in payments.values() if r['receipt_id'] in book['receipts']
                  and book['receipts'][r['receipt_id']]['broker'] == broker
                  and (not ctx.currency or book['receipts'][r['receipt_id']]['currency'] == ctx.currency)}))
        ctx.checkpoint('summary.after_broker')
    return dict(brokers=len(ctx.rules))
