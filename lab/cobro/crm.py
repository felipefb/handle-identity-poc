"""Client for the broker's vendor-owned CRM sandbox in lab/."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lab.crm_sandbox import submit, settle


def apply(state, receipt):
    return submit(state.db, state.now(), receipt, state.data / 'lab/crm-sandbox.json')


def ledger(state):
    settle(state.db, state.now())
    return {r[0] for r in state.db.execute('SELECT DISTINCT receipt_id FROM crm_ledger')}
