"""CRM vendor sandbox: independent request processing on the lab's shared clock."""
from datetime import timedelta
import json


def settle(db, now):
    db.execute('''CREATE TABLE IF NOT EXISTS crm_requests (
        receipt_id TEXT, amount REAL, visible_at TEXT, published INTEGER DEFAULT 0)''')
    stamp = now.isoformat().replace('+00:00', 'Z')
    for row in db.execute('SELECT rowid,* FROM crm_requests WHERE published=0 AND visible_at<=?', (stamp,)):
        db.execute('INSERT INTO crm_ledger VALUES (?,?,?)', (row['receipt_id'], row['visible_at'], row['amount']))
        db.execute('UPDATE crm_requests SET published=1 WHERE rowid=?', (row['rowid'],))


def submit(db, now, receipt, config_path):
    config = json.loads(config_path.read_text())
    settle(db, now)
    rid, amount = receipt['receipt_id'], receipt['amount']
    if amount >= config['approval_threshold']:
        raise TimeoutError('Payment awaits sandbox approval')
    number = db.execute('SELECT count(*) FROM crm_requests WHERE receipt_id=?', (rid,)).fetchone()[0] + 1
    delayed = amount >= config['slow_response_threshold'] and number in config['slow_request_numbers']
    delay = config['unconfirmed_until_seconds'] if delayed else 0
    visible_at = (now + timedelta(seconds=delay)).isoformat().replace('+00:00', 'Z')
    db.execute('INSERT INTO crm_requests(receipt_id,amount,visible_at) VALUES (?,?,?)', (rid, amount, visible_at))
    settle(db, now)
    if delay > config['client_deadline_seconds']:
        raise TimeoutError('Client response deadline elapsed')
    return 'recorded'
