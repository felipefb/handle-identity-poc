"""Load a delivered carrier book and join its product views through DN-7."""
import csv
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from dn7 import identity, resolve


def read_csv(path, delimiter=','):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def decimal_text(value, comma=False):
    try:
        text = value.replace('.', '').replace(',', '.') if comma else value
        return float(Decimal(text))
    except (InvalidOperation, ValueError, TypeError):
        return 0.0


def iso(value):
    return '-'.join(reversed(value.split('/'))) if value else ''


def build(root, as_of, rule_version=None):
    root = Path(root)
    if as_of not in ('2026-11-02', '2026-11-09'):
        raise ValueError('Choose 2026-11-02 or 2026-11-09')
    rule = identity.load_rule(version=rule_version)
    # Party records now come from rules/identity.py (UTF-8 explicit; same fields as before).
    records, policies, receipts = identity.party_records(root, as_of), {}, {}
    for broker in ('alder', 'birch'):
        folder = root / 'captures' / as_of / 'brujula' / broker
        for row in json.loads((folder / 'policies.json').read_text(encoding='utf-8'))['records']:
            key = f"brujula:{broker}:{row['policy_number']}"
            policies[key] = dict(policy_id=key, source='brujula', broker=broker, number=row['policy_number'],
                party_key=f"brujula/{broker}/{row['customer_reference']}", status=row['status'],
                term_start=row['term_start'], premium=decimal_text(row['premium']), currency=row['currency'],
                insured_name=row.get('insured_name'), line_of_business=row['line_of_business'])
        for row in json.loads((folder / 'receipts.json').read_text(encoding='utf-8'))['records']:
            key = f"brujula:{broker}:{row['policy_number']}:{row['receipt_number']}"
            receipts[key] = dict(receipt_id=key, policy_id=f"brujula:{broker}:{row['policy_number']}",
                source='brujula', broker=broker, status=row['status'], amount=decimal_text(row['amount']),
                currency=row['currency'], due_date=row['due_date'], grace_end=row.get('grace_end'),
                paid_on=row.get('paid_on'))
    folder = root / 'fixtures/aurora' / as_of
    for row in read_csv(folder / 'apolices.csv', ';'):
        key = f"aurora:{row['corretora']}:{row['numero_apolice']}"
        policies[key] = dict(policy_id=key, source='aurora', broker=row['corretora'], number=row['numero_apolice'],
            party_key=f"aurora/{row['corretora']}/{row['segurado_ref']}",
            status='active' if row['situacao'] == 'ATIVA' else 'cancelled', term_start=iso(row['inicio_vigencia']),
            premium=decimal_text(row['premio_total'], True), currency=row['moeda'],
            line_of_business={'AUTO': 'motor', 'FROTA': 'fleet', 'RESIDENCIAL': 'home', 'VIDA': 'life',
                              'ACIDENTES': 'accident', 'EMPRESARIAL': 'commercial', 'COLETIVO': 'group'}[row['ramo']])
    states = {'EM_ABERTO': 'outstanding', 'LIQUIDADO': 'paid', 'EM_CONCILIACAO': 'paid', 'CANCELADO': 'cancelled'}
    for row in read_csv(folder / 'cobrancas.csv', ';'):
        pk = f"aurora:{row['corretora']}:{row['numero_apolice']}"
        key = f"{pk}:{row['id_cobranca']}"
        default_due = date.fromisoformat(policies[pk]['term_start']) + timedelta(days=30)
        due = iso(row['vencimento']) or default_due.isoformat()
        receipts[key] = dict(receipt_id=key, policy_id=pk, source='aurora', broker=row['corretora'],
            status=states[row['status_cobranca']], amount=decimal_text(row['valor_parcela'], True),
            currency=row['moeda'], due_date=due, paid_on=iso(row.get('data_pagamento', '')))
    ledger = identity.ledger_for(root, as_of, rule) if rule.params['id_strategy'] == 'first_key_ledger' else None
    by_record, customers = resolve(records, rule, ledger)
    for p in policies.values():
        p['customer_id'] = by_record[p['party_key']]
    for r in receipts.values():
        policy = policies[r['policy_id']]
        r['customer_id'] = policy['customer_id']
        r['reminder_kind'] = 'group_contribution' if policy['line_of_business'] == 'group' else 'installment'
    return dict(as_of=as_of, by_record=by_record, customers=customers, policies=policies, receipts=receipts,
                rule_version=rule.stamp, ledger=ledger,
                review_queue=identity.resolve(records, rule)['review_queue'] if ledger else [])
