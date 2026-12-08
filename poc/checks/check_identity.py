"""Block on identity regressions. Exit 0 = green, 1 = regression.

Usage: python -I -X utf8 poc/checks/check_identity.py evidence/identity/summary.json poc/checks/expected_identity.json
       add --write-golden to (re)create the golden after a human reviewed the replay.
"""
import json
from pathlib import Path
import sys

GOLDEN_FIELDS = ('rule_version', 'cobro_customers', 'lake_customers', 'reminders_alder', 'reminders_birch',
                 'cross_broker_groups', 'largest_group', 'name_only_groups', 'outcome', 'review_queue',
                 'keys_with_changed_id', 'members_with_changed_id', 'notes', 'drafts', 'eval',
                 'outcomes', 'quality_flags', 'reminders_impact', 'waterfall', 'records_without_birth_date',
                 'households', 'same_name_households')


def golden_view(summary):
    return dict(baseline=summary['baseline'],
                versions={v: {d: {k: m[k] for k in GOLDEN_FIELDS} for d, m in rows.items()}
                          for v, rows in summary['versions'].items()})


def invariants(summary):
    problems = []
    base = summary['baseline']
    for v, rows in summary['versions'].items():
        for d, m in rows.items():
            where = f'{v} {d}'
            if not m.get('rule_version') or not m.get('stamps_agree'):
                problems.append(f'{where}: rule_version stamp missing or Cobro/lake stamps differ')
            if m['cobro_customers'] != m['lake_customers']:
                problems.append(f'{where}: Cobro {m["cobro_customers"]} != lake {m["lake_customers"]}')
            if v == 'v1':
                if m['parity_with_baseline'] is not True:
                    problems.append(f'{where}: v1 by_record differs from the original DN-7')
                for k in ('cobro_customers', 'reminders_alder', 'reminders_birch'):
                    if m[k] != base[d][k]:
                        problems.append(f'{where}: v1 {k}={m[k]} != baseline {base[d][k]}')
            else:
                if m['cross_broker_groups']:
                    problems.append(f'{where}: {m["cross_broker_groups"]} cross-broker groups')
                if m['notes']['orphan'] or m['notes']['mislinked']:
                    problems.append(f'{where}: notes orphan={m["notes"]["orphan"]} mislinked={m["notes"]["mislinked"]}')
                if m['drafts']['orphan']:
                    problems.append(f'{where}: {m["drafts"]["orphan"]} drafts silently orphaned')
                if m['review_queue'] != m.get('outcomes', {}).get('review', m['review_queue']):
                    problems.append(f'{where}: review queue size differs from outcome table')
                if m['waterfall'] and m['waterfall'][-1]['customers'] != m['cobro_customers']:
                    problems.append(f'{where}: waterfall ends at {m["waterfall"][-1]["customers"]}, '
                                    f'Cobro has {m["cobro_customers"]}')
                if m['waterfall'] and m['waterfall'][0]['customers'] != base[d]['cobro_customers']:
                    problems.append(f'{where}: waterfall starts at {m["waterfall"][0]["customers"]}, '
                                    f'baseline is {base[d]["cobro_customers"]}')
                if m['keys_with_changed_id']:
                    problems.append(f'{where}: {m["keys_with_changed_id"]} stable ids reassigned')
    return problems


def diff(expected, actual, path=''):
    if isinstance(expected, dict) and isinstance(actual, dict):
        out = []
        for k in sorted(set(expected) | set(actual)):
            out += diff(expected.get(k), actual.get(k), f'{path}.{k}' if path else k)
        return out
    return [] if expected == actual else [f'{path}: expected {expected!r}, got {actual!r}']


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    summary = json.loads(Path(args[0]).read_text(encoding='utf-8'))
    golden_path = Path(args[1])
    if '--write-golden' in argv:
        golden_path.write_text(json.dumps(golden_view(summary), indent=2, sort_keys=True, ensure_ascii=False) + '\n',
                               encoding='utf-8', newline='\n')
        print(f'golden written: {golden_path}')
        return 0
    problems = invariants(summary)
    problems += ['golden ' + p for p in diff(json.loads(golden_path.read_text(encoding='utf-8')), golden_view(summary))]
    for p in problems:
        print('FAIL', p)
    print('OK identity check' if not problems else f'{len(problems)} problem(s)')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
