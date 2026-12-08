"""Bring carrier changes and customer assignments into the saved book."""
import json


def feed(state, name):
    cursor = state.db.execute('SELECT seq FROM feed_cursor WHERE name=?', (name,)).fetchone()
    since = cursor[0] if cursor else 0
    rows = [json.loads(line) for line in (state.data / f'fixtures/feed/{name}.jsonl').read_text().splitlines()]
    return [r for r in rows if r['seq'] > since and r['available_at'] <= state.get('clock', 'utc')]


def save_cursor(state, name, seq):
    state.db.execute('INSERT INTO feed_cursor VALUES (?,?) ON CONFLICT(name) DO UPDATE SET seq=max(seq,?)',
                     (name, seq, seq))


def moves(ctx):
    state, count = ctx.state, 0
    for row in feed(state, 'key_moves'):
        book = state.book()
        old, new = row['from_customer_id'], row['to_customer_id']
        customer = book['customers'].pop(old, None)
        if customer:
            customer['customer_id'] = new
            book['customers'][new] = customer
        for collection in ('policies', 'receipts'):
            for item in book[collection].values():
                if item['customer_id'] == old:
                    item['customer_id'] = new
        book['by_record'] = {k: new if v == old else v for k, v in book['by_record'].items()}
        state.db.execute('BEGIN')
        try:
            state.put('book', 'current', book)
            for note in state.all('notes'):
                if note['customer_id'] == old:
                    note['customer_id'] = new
                    state.put('notes', note['id'], note)
            for draft in state.all('drafts'):
                if draft['customer_id'] == old and draft['status'] in ('pending', 'approved'):
                    draft['status'] = 'stale'
                    state.put('drafts', draft['id'], draft)
            save_cursor(state, 'key_moves', row['seq'])
            state.db.execute('COMMIT')
        except BaseException:
            state.db.execute('ROLLBACK')
            raise
        count += 1
        ctx.checkpoint('sync.after_move')
    return count


def sync(ctx):
    state = ctx.state
    rows = feed(state, 'changes')
    ctx.checkpoint('sync.after_read')
    if rows:
        # Reserve the delivered page before processing its records.
        save_cursor(state, 'changes', rows[-1]['seq'])
        ctx.checkpoint('sync.after_cursor_commit')
        book = state.book()
        for row in rows:
            receipt = book['receipts'][row['receipt_id']]
            receipt.update(row['fields'])
            if receipt['status'] == 'paid':
                state.put('payments', row['receipt_id'], dict(receipt, seq=row['seq'],
                          detected_at=state.get('clock', 'utc')))
            ctx.checkpoint('sync.after_change')
        state.put('book', 'current', book)
    return dict(changes=len(rows), moves=moves(ctx))
