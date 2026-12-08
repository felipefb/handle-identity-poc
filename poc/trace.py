"""Trace one customer value back to the raw capture lines and the rule that grouped them.

Usage: python -I -X utf8 poc/trace.py --customer "Joao Pedro da Costa Lima" --as-of 2026-11-09 [--rule-version v1]
       --customer accepts a customer id (customer-... / cust-...), a member key (source/broker/ref) or a name.

Chain printed: screen value (Cobro balance) -> receipts -> policies -> member records
-> capture file + line/index -> computed key + rule stamp. Money is re-read from the raw files
as Decimal and summed per currency (no FX conversion is ever applied).
"""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[1]


def raw_index(lab, as_of):
    """(kind, key) -> (file relative to lab, line/index, raw amount text) for parties, policies and receipts."""
    lab, idx = Path(lab), {}
    for broker in ('alder', 'birch'):
        folder = lab / 'captures' / as_of / 'brujula' / broker
        for kind, keyf in (('customers', lambda r: f"brujula/{broker}/{r['customer_reference']}"),
                           ('policies', lambda r: f"brujula:{broker}:{r['policy_number']}"),
                           ('receipts', lambda r: f"brujula:{broker}:{r['policy_number']}:{r['receipt_number']}")):
            path = folder / f'{kind}.json'
            for i, r in enumerate(json.loads(path.read_text(encoding='utf-8'))['records']):
                idx[keyf(r)] = (path.relative_to(lab).as_posix(), f'records[{i}]', r.get('amount'))
        path = lab / 'fixtures/crm' / broker / as_of / 'contacts.csv'
        with path.open(encoding='utf-8', newline='') as f:
            for i, r in enumerate(csv.DictReader(f), start=2):
                idx[f"crm/{broker}/{r['contact_id']}"] = (path.relative_to(lab).as_posix(), f'line {i}', None)
    folder = lab / 'fixtures/aurora' / as_of
    for name, keyf, amount in (('pessoas.csv', lambda r: f"aurora/{r['corretora']}/{r['ref']}", None),
                               ('apolices.csv', lambda r: f"aurora:{r['corretora']}:{r['numero_apolice']}", None),
                               ('cobrancas.csv', lambda r: f"aurora:{r['corretora']}:{r['numero_apolice']}:{r['id_cobranca']}",
                                'valor_parcela')):
        with (folder / name).open(encoding='utf-8', newline='') as f:
            for i, r in enumerate(csv.DictReader(f, delimiter=';'), start=2):
                idx[keyf(r)] = ((folder / name).relative_to(lab).as_posix(), f'line {i}', r.get(amount) if amount else None)
    return idx


def to_decimal(text, comma):
    """Raw money text -> Decimal. Aurora uses BRL decimal comma ('1.234,56'); Brujula uses a dot."""
    text = (text or '').strip()
    try:
        return Decimal(text.replace('.', '').replace(',', '.') if comma else text)
    except InvalidOperation:
        return None  # e.g. 'TBD' / 'A DEFINIR': Cobro silently shows 0.00; we report it as unknown


def find(book, identity, rule, who):
    if who in book['customers']:
        return who
    if who in book['by_record']:
        return book['by_record'][who]
    final = identity.follow(book.get('ledger'), who)[0]
    if final in book['customers']:
        return final
    want = identity.normalize_name(who, rule)
    hits = sorted({cid for cid, c in book['customers'].items()
                   for r in c['records'] if identity.normalize_name(r['name'], rule) == want})
    if not hits:
        raise SystemExit(f'no customer matches {who!r}')
    return hits


def trace(lab, as_of, version, who, out=print):
    lab = Path(lab).resolve()
    for p in (str(lab / 'cobro'), str(lab)):
        if p not in sys.path:
            sys.path.insert(0, p)
    from rules import identity
    import pipeline
    rule = identity.load_rule(version=version)
    book = pipeline.build(lab, as_of, version)
    found = find(book, identity, rule, who)
    ids = found if isinstance(found, list) else [found]
    idx = raw_index(lab, as_of)
    records = identity.party_records(lab, as_of)
    homes = identity.households(records, identity.resolve(records, rule), rule)
    result = []
    out(f'# trace {who!r} as_of={as_of} rule={book["rule_version"]} -> {len(ids)} customer(s)')
    for cid in ids:
        c = book['customers'][cid]
        receipts = [r for r in book['receipts'].values() if r['customer_id'] == cid]
        screen = round(sum(r['amount'] for r in receipts if r['status'] == 'outstanding'), 2)
        per_currency, unknown = {}, []
        for r in receipts:
            if r['status'] != 'outstanding':
                continue
            f, where, raw = idx[r['receipt_id']]
            value = to_decimal(raw, r['source'] == 'aurora')
            if value is None:
                unknown.append(f"{r['receipt_id']}={raw!r}")
                continue
            per_currency[r['currency']] = per_currency.get(r['currency'], Decimal('0')) + value
        brokers = sorted({m['broker'] for m in c['records']})
        out(f'\n## {cid} "{c["name"]}" brokers={brokers}')
        out(f'screen balance (Cobro /customers page, float sum, currencies mixed): {screen:,.2f}')
        out('balance from raw files (Decimal, per currency, no FX): '
            + (', '.join(f'{v} {k}' for k, v in sorted(per_currency.items())) or '0')
            + (f'; amount unknown (shown as 0.00 by Cobro): {", ".join(unknown)}' if unknown else ''))
        out('receipts (outstanding):')
        for r in sorted(receipts, key=lambda r: r['receipt_id']):
            if r['status'] == 'outstanding':
                f, where, raw = idx[r['receipt_id']]
                out(f'  {r["receipt_id"]} {raw} {r["currency"]} due {r["due_date"]}  <- {f} {where}')
        out('policies:')
        for pid in sorted({r['policy_id'] for r in receipts}):
            p = book['policies'][pid]
            f, where, _ = idx[pid]
            out(f'  {pid} holder={p["party_key"]} {p["line_of_business"]}  <- {f} {where}')
        out('member records -> key:')
        members = sorted(f"{m['source']}/{m['broker']}/{m['ref']}" for m in c['records'])
        for m in members:
            o = c['outcome'][m]
            f, where, _ = idx[m]
            out(f'  {m} name={records[m]["name"]!r} tax={records[m]["tax"]!r} birth={records[m]["birth_date"]!r}'
                + (f' address={records[m]["address"]!r}' if records[m].get('address') else '')
                + f'  <- {f} {where}')
            out(f'      key={c["key"]!r} ({o["status"]}/{o["reason"]})'
                + (f' quality_flag={o["quality_flag"]}' if o.get('quality_flag') else ''))
            if o.get('inferred_tax_id'):
                inf = o['inferred_tax_id']
                out(f'      inferred_tax_id={inf["value"]} (derived, raw tax unchanged; from_member={inf["from_member"]}, '
                    f'reason={o["reason"]}, rule={inf["rule_version"]})')
        for h in homes:
            if set(members) & {x for ms in h['members'].values() for x in ms}:
                out(f'household (link, not identity): {h["broker"]} "{h["address_norm"]}" '
                    f'{len(h["customer_keys"])} customers, same_name_household={h["same_name_household"]}')
        result.append(dict(customer_id=cid, brokers=brokers, screen=screen,
                           per_currency={k: str(v) for k, v in per_currency.items()}, unknown=unknown, members=members))
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--customer', required=True)
    ap.add_argument('--as-of', default='2026-11-09', choices=('2026-11-02', '2026-11-09'))
    ap.add_argument('--rule-version')
    ap.add_argument('--lab', type=Path, default=REPO / 'lab')
    args = ap.parse_args()
    trace(args.lab, args.as_of, args.rule_version, args.customer)


if __name__ == '__main__':
    main()
