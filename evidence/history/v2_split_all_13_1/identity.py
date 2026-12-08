"""customer.key: the single home of the customer identity rule.

Read by BOTH Cobro (cobro/dn7.py, cobro/pipeline.py) and the lake (lake/run.py).
Parameters live in rules/registry.json (entry "customer.key"); this module only
interprets them. Stdlib only, no global state.
"""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
import csv
import json
import os
from pathlib import Path
import re
import unicodedata

HERE = Path(__file__).resolve().parent
REGISTRY = HERE / 'registry.json'
LAB_ROOT = HERE.parent

_TOP_KEYS = {'id', 'applies_to', 'active', 'versions'}
_PARAM_KEYS = {'note', 'scope', 'tax_id', 'tax_label', 'name_norm', 'name_particles_kept', 'name_fallback',
               'id_strategy', 'redirect_requires', 'tax_id_conflict'}
_REQUIRED = {'scope', 'tax_id', 'name_norm', 'name_fallback', 'id_strategy'}
_TAX_KEYS = {'normalize', 'strip_chars', 'pattern', 'validate_check', 'check_alphabet', 'check_weights',
             'placeholders', 'invalid_policy'}
_CHOICES = {'scope': {'global', 'broker'}, 'name_norm': {'v1', 'v2'},
            'id_strategy': {'member_hash', 'first_key_ledger'},
            'invalid_policy': {'use_as_is', 'absent_with_alert'},
            'conflict': {'ambiguous', 'merge'}}


@dataclass(frozen=True)
class Rule:
    rule_id: str
    version: str
    params: dict
    stamp: str


def canonical_json(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def _fail(msg):
    raise ValueError('registry customer.key: ' + msg)


def _check_params(version, p):
    if not isinstance(p, dict):
        _fail(f'{version} must be an object')
    unknown = set(p) - _PARAM_KEYS
    if unknown:
        _fail(f'{version} unknown keys {sorted(unknown)}')
    missing = _REQUIRED - set(p)
    if missing:
        _fail(f'{version} missing keys {sorted(missing)}')
    for key in ('scope', 'name_norm', 'id_strategy'):
        if p[key] not in _CHOICES[key]:
            _fail(f'{version}.{key}={p[key]!r} not in {sorted(_CHOICES[key])}')
    tax = p['tax_id']
    if not isinstance(tax, dict) or set(tax) - _TAX_KEYS:
        _fail(f'{version}.tax_id unknown keys {sorted(set(tax) - _TAX_KEYS) if isinstance(tax, dict) else tax}')
    if tax.get('invalid_policy') not in _CHOICES['invalid_policy']:
        _fail(f'{version}.tax_id.invalid_policy={tax.get("invalid_policy")!r}')
    for flag in ('normalize', 'validate_check'):
        if not isinstance(tax.get(flag), bool):
            _fail(f'{version}.tax_id.{flag} must be true/false')
    if not isinstance(tax.get('placeholders'), list):
        _fail(f'{version}.tax_id.placeholders must be a list')
    if tax['validate_check'] and (not isinstance(tax.get('check_weights'), list)
                                  or not isinstance(tax.get('check_alphabet'), str)
                                  or not isinstance(tax.get('pattern'), str)):
        _fail(f'{version}.tax_id needs pattern, check_alphabet and check_weights to validate')
    fb = p['name_fallback']
    if (not isinstance(fb, dict) or set(fb) != {'enabled', 'requires_birth_date'}
            or not all(isinstance(v, bool) for v in fb.values())):
        _fail(f'{version}.name_fallback must be {{"enabled": bool, "requires_birth_date": bool}}')
    conflict = p.get('tax_id_conflict', {})
    if not isinstance(conflict, dict) or set(conflict) - {'on_birth_date_mismatch', 'on_name_disjoint'}:
        _fail(f'{version}.tax_id_conflict unknown keys')
    for k, v in conflict.items():
        if v not in _CHOICES['conflict']:
            _fail(f'{version}.tax_id_conflict.{k}={v!r} not in {sorted(_CHOICES["conflict"])}')
    if not isinstance(p.get('tax_label', 'id'), str):
        _fail(f'{version}.tax_label must be a string')


def load_rule(registry_path=None, rule_id='customer.key', version=None):
    """Load one version of the rule. version: explicit > $CUSTOMER_KEY_VERSION > 'active'."""
    path = Path(registry_path) if registry_path else REGISTRY
    entries = json.loads(path.read_text(encoding='utf-8'))
    entry = next((e for e in entries if e.get('id') == rule_id), None)
    if entry is None:
        _fail(f'no entry {rule_id!r} in {path}')
    unknown = set(entry) - _TOP_KEYS
    if unknown:
        _fail(f'unknown top-level keys {sorted(unknown)}')
    if not isinstance(entry.get('versions'), dict):
        _fail('versions must be an object')
    version = version or os.environ.get('CUSTOMER_KEY_VERSION') or entry.get('active')
    if version == 'active':
        version = entry.get('active')
    if version not in entry['versions']:
        _fail(f'version {version!r} does not exist (have {sorted(entry["versions"])})')
    params = entry['versions'][version]
    _check_params(version, params)
    stamp = f"{rule_id}@{version}#{sha256(canonical_json(params).encode()).hexdigest()[:8]}"
    return Rule(rule_id, version, params, stamp)


# ---------------------------------------------------------------- normalization

def normalize_name(name, rule):
    form = 'NFD' if rule.params['name_norm'] == 'v1' else 'NFKD'
    flat = ''.join(c for c in unicodedata.normalize(form, (name or '').lower()) if not unicodedata.combining(c))
    return ' '.join(sorted(re.findall('[a-z]+', flat)))


def normalize_tax_id(raw, rule):
    tax = rule.params['tax_id']
    if not raw:
        return ''
    if not tax['normalize']:
        return raw
    strip = tax.get('strip_chars', '')
    return ''.join(c for c in raw.strip().upper() if c not in strip)


def validate_tax_id(tax, rule):
    """-> (tax_or_empty, reason); reason in ok/empty/placeholder/bad_pattern/bad_check."""
    p = rule.params['tax_id']
    if not tax:
        return '', 'empty'
    if p['invalid_policy'] == 'use_as_is':
        return tax, 'ok'
    if tax in p['placeholders']:
        return '', 'placeholder'
    if p.get('pattern') and not re.fullmatch(p['pattern'], tax):
        return '', 'bad_pattern'
    if p['validate_check']:
        alphabet, weights = p['check_alphabet'], p['check_weights']
        total = sum(alphabet.index(c) * w for c, w in zip(tax[:len(weights)], weights))
        if alphabet[total % len(alphabet)] != tax[len(weights)]:
            return '', 'bad_check'
    return tax, 'ok'


def normalize_birth_date(value):
    """'YYYY-MM-DD' | '' ; accepts ISO and DD/MM/YYYY."""
    value = (value or '').strip()
    if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        return value
    m = re.fullmatch(r'(\d{2})/(\d{2})/(\d{4})', value)
    return f'{m[3]}-{m[2]}-{m[1]}' if m else ''


def _tokens(name_norm, rule):
    return set(name_norm.split()) - set(rule.params.get('name_particles_kept', []))


# ---------------------------------------------------------------- keys

def key_detail(record, rule, conflicts=None):
    """Full key computation for one record: key, reason, tax, tax_reason, name_norm, birth_date."""
    p = rule.params
    prefix = record['broker'] + '|' if p['scope'] == 'broker' else ''
    tax, tax_reason = validate_tax_id(normalize_tax_id(record.get('tax'), rule), rule)
    name_norm = normalize_name(record.get('name'), rule)
    birth = normalize_birth_date(record.get('birth_date'))
    member = f"{record['source']}/{record['broker']}/{record['ref']}"
    detail = dict(member=member, tax=tax, tax_reason=tax_reason, name_norm=name_norm, birth_date=birth)
    if tax:
        key = prefix + p.get('tax_label', 'id') + ':' + tax
        if conflicts and key in conflicts:
            return dict(detail, key=f"{prefix}review:{record['source']}/{record['ref']}",
                        reason='tax_id_shared_conflicting_identity', base_key=key)
        return dict(detail, key=key, reason='tax_ok')
    fb = p['name_fallback']
    if fb['enabled'] and not fb['requires_birth_date']:
        return dict(detail, key=prefix + 'name:' + name_norm, reason='name_only')
    if fb['enabled'] and birth:
        return dict(detail, key=prefix + 'name:' + name_norm + '|' + birth, reason='name_birth_date')
    return dict(detail, key=f"{prefix}solo:{record['source']}/{record['ref']}", reason='no_tax_no_birth_date')


def tax_conflicts(records, rule):
    """Tax groups whose members conflict (13.1): {base_key: {'fields': [...], 'members': [...]}}."""
    policy = rule.params.get('tax_id_conflict') or {}
    if not policy:
        return {}
    groups = defaultdict(list)
    for member, record in records.items():
        d = key_detail(record, rule)
        if d['reason'] == 'tax_ok':
            groups[d['key']].append(d)
    found = {}
    for key, members in groups.items():
        fields = set()
        for i, a in enumerate(members):
            for b in members[i + 1:]:
                if (policy.get('on_birth_date_mismatch') == 'ambiguous'
                        and a['birth_date'] and b['birth_date'] and a['birth_date'] != b['birth_date']):
                    fields.add('birth_date')
                if (policy.get('on_name_disjoint') == 'ambiguous'
                        and not (_tokens(a['name_norm'], rule) & _tokens(b['name_norm'], rule))):
                    fields.add('name')
        if fields:
            found[key] = dict(fields=sorted(fields), members=[
                dict(member=m['member'], name_norm=m['name_norm'], birth_date=m['birth_date'])
                for m in sorted(members, key=lambda m: m['member'])])
    return found


def customer_key(record, rule, conflicts=None):
    d = key_detail(record, rule, conflicts)
    return d['key'], d['reason']


def resolve(records, rule):
    """Group records. Returns dict(groups, by_member, details, outcome, review_queue, alerts, stamp)."""
    conflicts = tax_conflicts(records, rule)
    details = {m: key_detail(r, rule, conflicts) for m, r in sorted(records.items())}
    groups = defaultdict(list)
    for member, d in details.items():
        groups[d['key']].append(member)
    tax_names = defaultdict(set)  # (broker, name_norm) that sit in a valid tax group
    for member, d in details.items():
        if d['reason'] == 'tax_ok':
            tax_names[(records[member]['broker'], d['name_norm'])].add(d['key'])
    outcome, review, alerts = {}, [], []
    for member, d in details.items():
        broker = records[member]['broker']
        if d['tax_reason'] in ('placeholder', 'bad_check', 'bad_pattern'):
            alerts.append(dict(kind='tax_' + d['tax_reason'], member=member, raw=records[member].get('tax')))
        if d['reason'] == 'tax_id_shared_conflicting_identity':
            c = conflicts[d['base_key']]
            status, reason = 'ambiguous', d['reason']
            review.append(dict(member=member, reason=reason, tax_group=d['base_key'],
                               conflicting_fields=c['fields'], group=c['members']))
        elif d['reason'] == 'tax_ok':
            status, reason = 'resolved', 'tax_ok'
        elif tax_names.get((broker, d['name_norm'])):
            status, reason = 'ambiguous', 'name_matches_tax_group'
            review.append(dict(member=member, reason=reason, candidates=sorted(tax_names[(broker, d['name_norm'])]),
                               name_norm=d['name_norm'], birth_date=d['birth_date']))
        elif d['reason'] == 'no_tax_no_birth_date':
            status, reason = 'unresolved', d['reason']
        else:
            status, reason = 'resolved', d['reason']
        outcome[member] = dict(status=status, reason=reason, tax_reason=d['tax_reason'])
    return dict(groups=dict(groups), by_member={m: d['key'] for m, d in details.items()},
                details=details, outcome=outcome, review_queue=review, alerts=alerts, stamp=rule.stamp)


def customer_id(key, members, rule, ledger=None):
    if rule.params['id_strategy'] == 'member_hash':
        return 'customer-' + sha256('\n'.join(sorted(members)).encode()).hexdigest()[:12]
    if ledger and key in ledger['ids']:
        return ledger['ids'][key]
    return 'cust-' + sha256(key.encode()).hexdigest()[:12]


# ---------------------------------------------------------------- raw observations

def _read_csv(path, delimiter=','):
    with path.open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def _iso(value):
    return '-'.join(reversed(value.split('/'))) if value else ''


def party_records(root, as_of):
    """member_key 'source/broker/ref' -> record (same fields as cobro/pipeline.py). UTF-8 explicit."""
    root, records = Path(root), {}
    for broker in ('alder', 'birch'):
        path = root / 'captures' / as_of / 'brujula' / broker / 'customers.json'
        for row in json.loads(path.read_text(encoding='utf-8'))['records']:
            records[f"brujula/{broker}/{row['customer_reference']}"] = dict(
                source='brujula', broker=broker, ref=row['customer_reference'], name=row['name'],
                tax=row.get('tax_id') or '', email=row.get('email') or '', phone=row.get('phone') or '',
                birth_date=row.get('birth_date'), kind=row.get('kind'), do_not_contact='', updated=as_of)
        for row in _read_csv(root / 'fixtures/crm' / broker / as_of / 'contacts.csv'):
            records[f"crm/{broker}/{row['contact_id']}"] = dict(
                source='crm', broker=broker, ref=row['contact_id'], name=row['full_name'], tax=row['tax_id'],
                email=row['email'], phone=row['phone'], birth_date=_iso(row['birth_date']), kind=row['type'],
                do_not_contact=row['do_not_contact'], updated=row['updated_at'])
    for row in _read_csv(root / 'fixtures/aurora' / as_of / 'pessoas.csv', ';'):
        broker, ref = row['corretora'], row['ref']
        records[f'aurora/{broker}/{ref}'] = dict(
            source='aurora', broker=broker, ref=ref, name=row['nome'], tax=row['documento'], email=row['email'],
            phone=row['telefone'], birth_date=_iso(row['data_nascimento']),
            kind='company' if row['tipo'] == 'PJ' else 'person', do_not_contact='', updated=as_of)
    return records


def capture_dates(root, as_of=None):
    dates = sorted(p.name for p in (Path(root) / 'captures').iterdir()
                   if p.is_dir() and re.fullmatch(r'\d{4}-\d{2}-\d{2}', p.name))
    return [d for d in dates if as_of is None or d <= as_of]


def input_files(root, as_of):
    root = Path(root)
    files = sorted((root / 'captures' / as_of).rglob('customers.json'))
    files += sorted((root / 'fixtures/crm').glob(f'*/{as_of}/contacts.csv'))
    files.append(root / 'fixtures/aurora' / as_of / 'pessoas.csv')
    return {f.relative_to(root).as_posix(): sha256(f.read_bytes()).hexdigest() for f in files}


# ---------------------------------------------------------------- stable id ledger (D6, D7)

def _id_map(resolution, rule, ledger=None):
    return {m: customer_id(k, ms, rule, ledger) for k, ms in resolution['groups'].items() for m in ms}


def ledger_for(root, as_of, rule, feeds_dir=None, registry_path=None):
    """Replay every capture date <= as_of in order; id = hash(current key) + redirects for ids that vanish."""
    root = Path(root)
    legacy_rule = load_rule(registry_path, version='v1')
    ledger = dict(rule_version=rule.stamp, as_of=as_of, dates=[], ids={}, live={}, moves=[], redirects={},
                  retired={}, alerts=[], inputs={})
    prev_ids, prev_details = {}, {}
    for date in capture_dates(root, as_of):
        records = party_records(root, date)
        res = resolve(records, rule)
        for key in sorted(res['groups']):
            ledger['ids'].setdefault(key, customer_id(key, res['groups'][key], rule))
        ids = {m: ledger['ids'][k] for m, k in res['by_member'].items()}
        live = {}
        for m, cid in ids.items():
            live.setdefault(cid, []).append(m)
        for m in sorted(prev_ids):  # D7: log of members whose id changed
            if m in ids and ids[m] != prev_ids[m]:
                ledger['moves'].append(dict(as_of=date, member=m, **{'from': prev_ids[m]}, to=ids[m],
                                            reason='key_change:' + prev_details[m]['key'] + ' -> '
                                            + res['details'][m]['key']))
        old_live = {}
        for m, cid in prev_ids.items():
            old_live.setdefault(cid, []).append(m)
        required = rule.params.get('redirect_requires', ['same_name_norm', 'same_birth_date'])
        for old, members in sorted(old_live.items()):
            if old in live:
                continue
            still = [m for m in members if m in ids]
            keep = [m for m in still
                    if ('same_name_norm' not in required
                        or res['details'][m]['name_norm'] == prev_details[m]['name_norm'])
                    and ('same_birth_date' not in required
                         or res['details'][m]['birth_date'] == prev_details[m]['birth_date'])]
            succ = sorted({ids[m] for m in keep})
            if len(succ) == 1:
                ledger['redirects'][old] = dict(to=succ[0], reason='key_change', as_of=date)
            else:
                reason = ('no_member_left' if not still else 'identity_changed' if not succ
                          else 'multiple_successors')
                ledger['retired'][old] = dict(reason=reason, as_of=date, candidates=succ,
                                              members=sorted(members))
                ledger['alerts'].append(dict(kind='id_retired', id=old, reason=reason, as_of=date,
                                             members=sorted(members)))
        legacy = resolve(records, legacy_rule)  # DN-7 ids of this date -> v2 ids
        for key, members in sorted(legacy['groups'].items()):
            old = customer_id(key, members, legacy_rule)
            if old in ledger['redirects'] or old in ledger['retired'] or old in live:
                continue
            succ = sorted({ids[m] for m in members})
            if len(succ) == 1:
                ledger['redirects'][old] = dict(to=succ[0], reason='legacy_dn7', as_of=date)
            else:
                ledger['retired'][old] = dict(reason='legacy_split', as_of=date, candidates=succ,
                                              members=sorted(members))
        ledger['dates'].append(date)
        ledger['inputs'][date] = input_files(root, date)
        prev_ids, prev_details, current_live = ids, res['details'], live
    ledger['live'] = {cid: sorted(ms) for cid, ms in sorted(current_live.items())}
    feeds = Path(feeds_dir) if feeds_dir else root / 'fixtures/feed'
    moves_path = feeds / 'key_moves.jsonl'
    if moves_path.exists():
        for line in moves_path.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if row['available_at'][:10] > as_of:
                continue
            src, dst = row['from_customer_id'], row['to_customer_id']
            target, _ = follow(ledger, dst)
            current, _ = follow(ledger, src)
            if target and current and target != current:
                ledger['alerts'].append(dict(kind='feed_conflict', seq=row['seq'], **{'from': src}, to=dst,
                                             ledger_says=current, feed_says=target))
            elif target and src not in ledger['live'] and src not in ledger['redirects']:
                ledger['redirects'][src] = dict(to=target, reason='key_moves', as_of=row['available_at'][:10])
    ledger['redirects'] = dict(sorted(ledger['redirects'].items()))
    ledger['retired'] = dict(sorted(ledger['retired'].items()))
    return ledger


def follow(ledger, cid):
    """-> (final_id | None, status) ; status in ok/redirected/retired/unknown/cycle."""
    if ledger is None:
        return cid, 'ok'
    seen, current = [], cid
    for _ in range(10):
        if current in ledger['live']:
            return current, 'ok' if current == cid else 'redirected'
        if current in seen:
            return None, 'cycle'
        seen.append(current)
        if current in ledger['redirects']:
            current = ledger['redirects'][current]['to']
            continue
        if current in ledger['retired']:
            return None, 'retired'
        return None, 'unknown'
    return None, 'cycle'
