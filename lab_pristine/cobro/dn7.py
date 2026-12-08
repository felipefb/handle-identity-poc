"""DN-7 customer resolver. All source member keys are retained for inspection."""
from collections import Counter, defaultdict
from hashlib import sha256
import argparse
import csv
import json
from pathlib import Path
import re
import unicodedata


def normalized(name):
    flat = ''.join(c for c in unicodedata.normalize('NFD', name.lower()) if not unicodedata.combining(c))
    return ' '.join(sorted(re.findall('[a-z]+', flat)))


def resolve(records):
    groups = defaultdict(list)
    for key, row in sorted(records.items()):
        groups['id:' + row['tax'] if row['tax'] else 'name:' + normalized(row['name'])].append(key)
    by_record, customers = {}, {}
    for members in groups.values():
        customer_id = 'customer-' + sha256('\n'.join(sorted(members)).encode()).hexdigest()[:12]
        values, emails = {}, Counter()
        for key in sorted(members, key=lambda k: (records[k]['updated'], k)):
            row = records[key]
            values.update({k: v for k, v in row.items() if v})
            if row['email']:
                emails[row['email']] += 1
            by_record[key] = customer_id
        contact = min(emails, key=lambda e: (-emails[e], e)) if emails else ''
        customers[customer_id] = dict(customer_id=customer_id, name=values['name'],
            contact=contact, profile=values, records=[records[k] for k in members])
    return by_record, customers


def main():
    from pipeline import build
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--as-of', default='2026-11-09')
    parser.add_argument('--eval', type=Path)
    args = parser.parse_args()
    book = build(args.data, args.as_of)
    if args.eval:
        pairs = list(csv.DictReader(args.eval.open()))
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
