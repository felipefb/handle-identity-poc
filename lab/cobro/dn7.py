"""DN-7 customer resolver. All source member keys are retained for inspection."""
from collections import Counter
import argparse
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rules import identity  # single home of customer.key (rules/registry.json)


def normalized(name):
    return identity.normalize_name(name, identity.load_rule(version='v1'))


def resolve(records, rule=None, ledger=None):
    rule = rule or identity.load_rule(version='v1')
    resolution = identity.resolve(records, rule)
    by_record, customers = {}, {}
    for group_key, members in resolution['groups'].items():
        customer_id = identity.customer_id(group_key, members, rule, ledger)
        values, emails = {}, Counter()
        for key in sorted(members, key=lambda k: (records[k]['updated'], k)):
            row = records[key]
            values.update({k: v for k, v in row.items() if v})
            if row['email']:
                emails[row['email']] += 1
            by_record[key] = customer_id
        contact = min(emails, key=lambda e: (-emails[e], e)) if emails else ''
        customers[customer_id] = dict(customer_id=customer_id, name=values['name'],
            contact=contact, profile=values, records=[records[k] for k in members],
            key=group_key, outcome={k: resolution['outcome'][k] for k in members}, rule_version=rule.stamp)
    return by_record, customers


def main():
    from pipeline import build
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--as-of', default='2026-11-09')
    parser.add_argument('--eval', type=Path)
    parser.add_argument('--rule-version')
    args = parser.parse_args()
    book = build(args.data, args.as_of, args.rule_version)
    if args.eval:
        pairs = list(csv.DictReader(args.eval.open(encoding='utf-8')))
        def prediction(pair):
            a = book['by_record'].get(pair['left'])
            b = book['by_record'].get(pair['right'])
            return 'same' if a is not None and a == b else 'different'
        correct = sum(prediction(p) == p['expected'] for p in pairs)
        print(json.dumps(dict(correct=correct, total=len(pairs), accuracy=correct / len(pairs))))
    else:
        print(json.dumps(book['customers'], ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
