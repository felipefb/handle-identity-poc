"""Local book, team documents and job state. All dates come from the saved clock."""
from datetime import datetime, timedelta, timezone
import json
import sqlite3

from pipeline import build
from crm import settle


class State:
    def __init__(self, path, data):
        self.path, self.data = path, data
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
            PRAGMA journal_mode=WAL;
            PRAGMA synchronous=NORMAL;
            CREATE TABLE IF NOT EXISTS documents (
                kind TEXT, id TEXT, value TEXT, PRIMARY KEY(kind,id));
            CREATE TABLE IF NOT EXISTS drafts (id TEXT PRIMARY KEY, receipt_id TEXT, customer_id TEXT,
                recipient TEXT, contact TEXT, status TEXT, value TEXT);
            CREATE TABLE IF NOT EXISTS outbox (draft_id TEXT, receipt_id TEXT, contact TEXT, sent_at TEXT);
            CREATE TABLE IF NOT EXISTS crm_ledger (receipt_id TEXT, applied_at TEXT, amount REAL);
            CREATE TABLE IF NOT EXISTS feed_cursor (name TEXT PRIMARY KEY, seq INTEGER);
            CREATE TABLE IF NOT EXISTS job_runs (id INTEGER PRIMARY KEY, job TEXT, broker TEXT,
                trigger TEXT, started_at TEXT, health TEXT, detail TEXT, outcome TEXT);
        ''')
        if 'outcome' not in {r[1] for r in self.db.execute('PRAGMA table_info(job_runs)')}:
            self.db.execute('ALTER TABLE job_runs ADD COLUMN outcome TEXT')
            self.db.execute('UPDATE job_runs SET outcome=health')
        if not self.all('book'):
            self.put('book', 'current', build(data, '2026-11-02'))
            for kind in ('notes', 'reports', 'do_not_contact', 'drafts', 'history'):
                for row in json.loads((data / 'cobro/seed' / f'{kind}.json').read_text(encoding='utf-8')):
                    self.put(kind, row['id'], row)
        if not self.all('clock'):
            self.set_clock('2026-11-02T00:00:00Z')

    def put(self, kind, key, value):
        if kind == 'drafts':
            self.db.execute('INSERT OR REPLACE INTO drafts VALUES (?,?,?,?,?,?,?)',
                            (key, value['receipt_id'], value['customer_id'], value['recipient'],
                             value['contact'], value['status'], json.dumps(value)))
        else:
            self.db.execute('INSERT OR REPLACE INTO documents VALUES (?,?,?)', (kind, key, json.dumps(value)))

    def all(self, kind):
        if kind == 'drafts':
            rows = self.db.execute('SELECT value FROM drafts ORDER BY id')
        else:
            rows = self.db.execute('SELECT value FROM documents WHERE kind=? ORDER BY id', (kind,))
        return [json.loads(r[0]) for r in rows]

    def get(self, kind, key, default=None):
        row = self.db.execute('SELECT value FROM documents WHERE kind=? AND id=?', (kind, key)).fetchone()
        return json.loads(row[0]) if row else default

    def book(self):
        return self.get('book', 'current')

    def refresh(self, as_of):
        book = build(self.data, as_of)
        self.put('book', 'current', book)
        self.track(book)
        return dict(as_of=as_of, receipts=len(book['receipts']), customers=len(book['customers']))

    def track(self, book):
        copies = {r['receipt_id']: r for r in self.all('history') if 'amount' in r}
        for rid, receipt in book['receipts'].items():
            row = copies.get(rid)
            if row and receipt['status'] == 'paid' and row.get('status') != 'paid':
                detected = max(self.now().date().isoformat(), book['as_of'], receipt.get('paid_on') or '')
                row.update(status='paid', paid_on=detected)
            elif row is None and receipt['status'] == 'outstanding' and receipt['amount'] > 0:
                row = dict(id='case-'+rid, receipt_id=rid, amount=receipt['amount'],
                           broker=receipt['broker'], currency=receipt['currency'], status='open')
            if row:
                self.put('history', row['id'], row)

    def now(self):
        return datetime.fromisoformat(self.get('clock', 'utc').replace('Z', '+00:00'))

    def set_clock(self, value):
        stamp = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if stamp.tzinfo is None:
            raise ValueError('The clock needs an explicit UTC offset')
        stamp = stamp.astimezone(timezone.utc).isoformat().replace('+00:00', 'Z')
        self.put('clock', 'utc', stamp)
        settle(self.db, self.now())
        return stamp

    def advance(self, seconds):
        return self.set_clock((self.now() + timedelta(seconds=seconds)).isoformat())

    def status(self):
        latest = {}
        for row in self.db.execute('SELECT * FROM job_runs ORDER BY id'):
            latest[row['job']] = dict(health=row['health'], started_at=row['started_at'],
                                      broker=row['broker'], detail=json.loads(row['detail']))
        return dict(clock=self.get('clock', 'utc'), jobs={name: latest.get(name, dict(health='warning',
                    detail='Not run yet')) for name in ('sync', 'remind', 'dispatch', 'crm_push', 'summary')})
