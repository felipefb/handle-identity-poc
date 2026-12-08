"""One-thread clock and replay runner for the team's job probes."""
import json
from zoneinfo import ZoneInfo

from jobs import JOBS, SCHEDULED

CHECKPOINTS = {'sync.after_read', 'sync.after_cursor_commit', 'sync.after_change', 'sync.after_move',
               'remind.after_read', 'remind.after_draft', 'dispatch.after_lease', 'dispatch.before_send',
               'dispatch.after_send', 'crm_push.after_payment', 'summary.after_broker'}


class Interrupted(Exception):
    pass


class TransactionOverlap(Exception):
    pass


class Replay:
    def __init__(self, at, action):
        name, _, hit = at.partition(':')
        self.name, self.hit, self.action = name, int(hit or 1), action
        self.seen = 0
        if name not in CHECKPOINTS:
            raise ValueError('Unknown checkpoint: ' + name)
        if self.hit < 1:
            raise ValueError('Checkpoint occurrence must be positive')

    def checkpoint(self, name):
        if name == self.name:
            self.seen += 1
            if self.seen == self.hit:
                self.action()


class Context:
    def __init__(self, state, broker, trigger, run_id, replay, rules, currency):
        self.state, self.broker, self.trigger = state, broker, trigger
        self.run_id, self.replay, self.rules = run_id, replay, rules
        self.currency = currency

    def checkpoint(self, name):
        if self.replay:
            self.replay.checkpoint(name)


def run_job(state, name, trigger='manual', broker=None, replay=None, currency=None, now=True):
    rules = json.loads((state.data / 'cobro/rules.json').read_text())
    brokers = [broker] if broker else list(rules) if name == 'remind' else ['all']
    outcomes = []
    for account in brokers:
        if name == 'remind' and not now:
            local = state.now().astimezone(ZoneInfo(rules[account]['timezone']))
            if local.hour != rules[account]['hour'] or local.minute > 15:
                outcomes.append(dict(job=name, broker=account, skipped='outside schedule window'))
                continue
        cursor = state.db.execute('INSERT INTO job_runs(job,broker,trigger,started_at,health,detail,outcome) '
                                  'VALUES (?,?,?,?,?,?,?)',
                                  (name, account, trigger, state.get('clock', 'utc'), 'warning', '{}', 'running'))
        run_id = cursor.lastrowid
        ctx = Context(state, account, trigger, str(run_id), replay, rules, currency)
        try:
            result = (SCHEDULED if trigger == 'schedule' else JOBS)[name](ctx)
        except Exception as exc:
            if state.db.in_transaction:
                state.db.execute('ROLLBACK')
            state.db.execute('UPDATE job_runs SET health=?,outcome=?,detail=? WHERE id=?',
                             ('failed', 'failed', json.dumps(dict(error=str(exc))), run_id))
            raise
        state.db.execute('UPDATE job_runs SET health=?,outcome=?,detail=? WHERE id=?',
                         ('ok', 'ok', json.dumps(result), run_id))
        outcomes.append(dict(job=name, broker=account, run_id=run_id, **result))
    return outcomes


def tick(state, minutes):
    if minutes < 0:
        raise ValueError('Minutes must not be negative')
    rules = json.loads((state.data / 'cobro/rules.json').read_text())
    for _ in range(minutes):
        state.advance(60)
        for name in ('sync', 'dispatch', 'crm_push'):
            run_job(state, name, 'schedule')
        for broker, rule in rules.items():
            local = state.now().astimezone(ZoneInfo(rule['timezone']))
            last = state.get('schedule', broker, '')
            # The stored stamp is already ISO; use its date when comparing with today's slot.
            if local.hour == rule['hour'] and local.minute <= 15 and last[:10] != local.date().isoformat():
                run_job(state, 'remind', 'schedule', broker)
        day = state.now().date().isoformat()
        if state.get('schedule', 'summary') != day:
            run_job(state, 'cima_import', 'schedule')
            run_job(state, 'summary', 'schedule')
            state.put('schedule', 'summary', day)
    return dict(clock=state.get('clock', 'utc'), minutes=minutes)
