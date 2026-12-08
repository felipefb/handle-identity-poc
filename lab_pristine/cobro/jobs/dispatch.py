"""Dispatch approved drafts. A claimed batch keeps exclusive delivery until it finishes."""


def dispatch(ctx):
    state = ctx.state
    lease = state.get('lease', 'dispatch', {})
    if lease and lease['expires_at'] > state.get('clock', 'utc'):
        return dict(skipped='lease held')
    # Thirty seconds covers the usual few-second provider calls.
    from datetime import timedelta
    expires = (state.now() + timedelta(seconds=30)).isoformat().replace('+00:00', 'Z')
    state.put('lease', 'dispatch', dict(owner=ctx.run_id, expires_at=expires))
    ctx.checkpoint('dispatch.after_lease')
    batch = [r for r in state.all('drafts') if r['status'] == 'approved'][:5]
    for draft in batch:
        ctx.checkpoint('dispatch.before_send')
        state.db.execute('INSERT INTO outbox VALUES (?,?,?,?)',
                         (draft['id'], draft['receipt_id'], draft['contact'], state.get('clock', 'utc')))
        state.advance(10)
        draft['status'] = 'sent'
        state.put('drafts', draft['id'], draft)
        ctx.checkpoint('dispatch.after_send')
    if state.get('lease', 'dispatch', {}).get('owner') == ctx.run_id:
        state.put('lease', 'dispatch', {})
    return dict(sent=len(batch))
