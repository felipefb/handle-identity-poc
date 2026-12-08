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
               'id_strategy', 'redirect_requires', 'tax_id_conflict', 'tax_id_fit', 'address'}
_REQUIRED = {'scope', 'tax_id', 'name_norm', 'name_fallback', 'id_strategy'}
_TAX_KEYS = {'normalize', 'strip_chars', 'pattern', 'validate_check', 'check_alphabet', 'check_weights',
             'placeholders', 'invalid_policy'}
_CHOICES = {'scope': {'global', 'broker'}, 'name_norm': {'v1', 'v2'},
            'id_strategy': {'member_hash', 'first_key_ledger'},
            'invalid_policy': {'use_as_is', 'absent_with_alert'},
            'conflict': {'ambiguous', 'merge'}}
_FIT_CHOICES = {'on_initials_mismatch': {'drop_tax_flag', 'keep'},
                'on_date_mismatch': {'reassign_or_review', 'review', 'keep'},
                'on_missing_date_initials_fit': {'join_if_same_name', 'review'}}
_FIT_KEYS = {'enabled', 'surname_particles', 'single_surname_letter', 'organization_kinds',
             'infer_tax_from_name_birth'} | set(_FIT_CHOICES)
_ADDRESS_KEYS = {'enabled', 'norm', 'name_address_match', 'households'}
_ADDRESS_NORMS = {'address_norm.v1'}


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
    fit = p.get('tax_id_fit', {'enabled': False})
    if not isinstance(fit, dict) or set(fit) - _FIT_KEYS or not isinstance(fit.get('enabled'), bool):
        _fail(f'{version}.tax_id_fit must be an object with "enabled" (bool) and keys in {sorted(_FIT_KEYS)}')
    if fit['enabled']:
        if set(fit) != _FIT_KEYS:
            _fail(f'{version}.tax_id_fit missing keys {sorted(_FIT_KEYS - set(fit))}')
        for k, choices in _FIT_CHOICES.items():
            if fit[k] not in choices:
                _fail(f'{version}.tax_id_fit.{k}={fit[k]!r} not in {sorted(choices)}')
        if not isinstance(fit['infer_tax_from_name_birth'], bool):
            _fail(f'{version}.tax_id_fit.infer_tax_from_name_birth must be true/false')
        if p.get('tax_id_conflict'):
            _fail(f'{version}: tax_id_fit replaces tax_id_conflict (13.3); use only one')
    addr = p.get('address', {'enabled': False})
    if not isinstance(addr, dict) or set(addr) - _ADDRESS_KEYS or not isinstance(addr.get('enabled'), bool):
        _fail(f'{version}.address must be an object with "enabled" (bool) and keys in {sorted(_ADDRESS_KEYS)}')
    if addr['enabled']:
        if set(addr) != _ADDRESS_KEYS:
            _fail(f'{version}.address missing keys {sorted(_ADDRESS_KEYS - set(addr))}')
        if addr['norm'] not in _ADDRESS_NORMS:
            _fail(f'{version}.address.norm={addr["norm"]!r} not in {sorted(_ADDRESS_NORMS)}')
        for k in ('name_address_match', 'households'):
            if not isinstance(addr[k], bool):
                _fail(f'{version}.address.{k} must be true/false')
        if addr['name_address_match'] and not fit['enabled']:
            _fail(f'{version}.address.name_address_match needs tax_id_fit (it anchors on documents with fit)')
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


def address_params(rule):
    """The 'address' block (13.5) or a disabled default (v1 and older versions have none)."""
    return rule.params.get('address') or {'enabled': False, 'name_address_match': False, 'households': False}


def normalize_address(text, rule):
    """address_norm.v1: no accents, lower case, runs of spaces/punctuation collapsed to one space."""
    flat = ''.join(c for c in unicodedata.normalize('NFKD', (text or '').lower()) if not unicodedata.combining(c))
    return ' '.join(re.findall('[a-z0-9]+', flat))


def _tokens(name_norm, rule):
    return set(name_norm.split()) - set(rule.params.get('name_particles_kept', []))


# ---------------------------------------------------------------- keys

def key_detail(record, rule, context=None):
    """Full key computation for one record: key, reason, tax, tax_reason, name_norm, birth_date.

    context: output of group_context() (group-level decisions that need every record, 13.1/13.3).
    A record decided by the tax id fit check (13.3) returns that decision; raw fields are never changed.
    """
    p = rule.params
    prefix = record['broker'] + '|' if p['scope'] == 'broker' else ''
    tax, tax_reason = validate_tax_id(normalize_tax_id(record.get('tax'), rule), rule)
    name_norm = normalize_name(record.get('name'), rule)
    birth = normalize_birth_date(record.get('birth_date'))
    member = f"{record['source']}/{record['broker']}/{record['ref']}"
    detail = dict(member=member, tax=tax, tax_reason=tax_reason, name_norm=name_norm, birth_date=birth)
    context = context or {}
    if member in context.get('fit', {}):
        return dict(detail, **context['fit'][member])
    conflicts = context.get('conflicts', context if 'fit' not in context else {})
    if tax:
        key = prefix + p.get('tax_label', 'id') + ':' + tax
        if conflicts and key in conflicts:
            return dict(detail, key=f"{prefix}review:{record['source']}/{record['ref']}",
                        reason='tax_id_shared_conflicting_identity', base_key=key)
        return dict(detail, key=key, reason='tax_ok')
    return dict(detail, **_fallback_key(record, rule, prefix, name_norm, birth))


def _fallback_key(record, rule, prefix, name_norm, birth):
    fb = rule.params['name_fallback']
    if fb['enabled'] and not fb['requires_birth_date']:
        return dict(key=prefix + 'name:' + name_norm, reason='name_only')
    if fb['enabled'] and birth:
        return dict(key=prefix + 'name:' + name_norm + '|' + birth, reason='name_birth_date')
    return dict(key=f"{prefix}solo:{record['source']}/{record['ref']}", reason='no_tax_no_birth_date')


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


# ---------------------------------------------------------------- tax id fit (13.3)

def _flat_words(text):
    flat = ''.join(c for c in unicodedata.normalize('NFKD', (text or '').lower()) if not unicodedata.combining(c))
    return re.findall('[a-z]+', flat)


def expected_initials(record, rule):
    """Two letters the exercise tax id format predicts from the name (source-notes/tax-id-format.md).

    Person: first letter of each of the two surnames, particles ignored, 'X' for one surname.
    'SURNAME1 SURNAME2, Given' (CRM) -> surnames before the comma; otherwise the last two words
    (the last word only when the name has fewer than three words). Organization: first two letters.
    """
    fit = rule.params['tax_id_fit']
    name = record.get('name') or ''
    if record.get('kind') in fit['organization_kinds']:
        return ''.join(_flat_words(name))[:2].upper()
    particles = set(fit['surname_particles'])
    if ',' in name:
        surnames = [w for w in _flat_words(name.split(',')[0]) if w not in particles]
    else:
        words = [w for w in _flat_words(name) if w not in particles]
        surnames = words[-2:] if len(words) >= 3 else words[-1:]
    letters = ''.join(w[0] for w in surnames[:2]).upper()
    return letters if len(letters) == 2 else (letters + fit['single_surname_letter'])[:2]


def tax_fit(tax, record, rule):
    """-> (initials_ok, date_ok). date_ok is None when the record has no birth date."""
    birth = normalize_birth_date(record.get('birth_date'))
    initials_ok = expected_initials(record, rule) == tax[:2]
    date_ok = None if not birth else birth[2:4] + birth[5:7] + birth[8:10] == tax[2:8]
    return initials_ok, date_ok


def group_context(records, rule):
    """Group-level decisions that need all records of one capture: 13.1 conflicts or 13.3 fit check.

    Returns {'conflicts': {...}, 'fit': {member: decision}, 'quality_flags': [...], 'review': [...]}.
    Every decision stays inside one broker (scope); raw source fields are never overwritten: an
    inferred tax id is a separate derived field with provenance (from_member, rule_version).
    """
    fit = rule.params.get('tax_id_fit') or {'enabled': False}
    ctx = dict(conflicts=tax_conflicts(records, rule), fit={}, quality_flags=[], review=[])
    if not fit['enabled']:
        return ctx
    p = rule.params
    label = p.get('tax_label', 'id')
    base = {m: key_detail(r, rule) for m, r in sorted(records.items())}
    prefix = {m: (records[m]['broker'] + '|' if p['scope'] == 'broker' else '') for m in base}
    fits = {m: tax_fit(d['tax'], records[m], rule) for m, d in base.items() if d['tax']}
    taxes_by_broker = defaultdict(set)
    anchors = defaultdict(list)  # (broker, tax) -> members with full fit
    for m, (ini, dt) in fits.items():
        taxes_by_broker[records[m]['broker']].add(base[m]['tax'])
        if ini and dt:
            anchors[(records[m]['broker'], base[m]['tax'])].append(m)
    decided = {}
    for m, (ini, dt) in sorted(fits.items()):
        d, broker, tax = base[m], records[m]['broker'], base[m]['tax']
        tax_key = prefix[m] + label + ':' + tax
        if ini and dt:  # rule 1
            decided[m] = dict(key=tax_key, reason='tax_id_fit', status='resolved')
        elif not ini and fit['on_initials_mismatch'] == 'drop_tax_flag':  # rule 3
            decided[m] = dict(_fallback_key(records[m], rule, prefix[m], d['name_norm'], d['birth_date']),
                              reason='tax_id_not_owned', status='resolved', quality_flag='tax_id_not_owned',
                              source_tax_id=tax, expected_initials=expected_initials(records[m], rule))
            ctx['quality_flags'].append(dict(flag='tax_id_not_owned', member=m, source_tax_id=tax,
                                             expected_initials=expected_initials(records[m], rule),
                                             name=records[m].get('name'), birth_date=d['birth_date'],
                                             owners=sorted(anchors.get((broker, tax), []))))
        elif dt is False and fit['on_date_mismatch'] != 'keep':
            alts = sorted(t for t in taxes_by_broker[broker] if t != tax and all(tax_fit(t, records[m], rule)))
            if fit['on_date_mismatch'] == 'reassign_or_review' and len(alts) == 1:  # rule 4
                decided[m] = dict(key=prefix[m] + label + ':' + alts[0], reason='tax_id_reassigned_by_fit',
                                  status='resolved', quality_flag='tax_id_reassigned', source_tax_id=tax,
                                  inferred_tax_id=dict(value=alts[0], from_member=min(
                                      anchors.get((broker, alts[0]), ['']) ), rule_version=rule.stamp))
                ctx['quality_flags'].append(dict(flag='tax_id_reassigned', member=m, source_tax_id=tax,
                                                 reassigned_to=alts[0], name=records[m].get('name'),
                                                 birth_date=d['birth_date']))
            else:  # rule 6
                decided[m] = dict(key=f"{prefix[m]}review:{records[m]['source']}/{records[m]['ref']}",
                                  reason='tax_id_date_conflict', status='ambiguous', base_key=tax_key)
                ctx['review'].append(dict(member=m, reason='tax_id_date_conflict', tax_group=tax_key,
                                          name=records[m].get('name'), birth_date=d['birth_date'],
                                          tax_date=tax[2:8], alternatives=alts,
                                          group=sorted(anchors.get((broker, tax), []))))
        elif dt is None:  # rule 5
            owners = anchors.get((broker, tax), [])
            same = not owners or any(base[o]['name_norm'] == d['name_norm'] for o in owners)
            if same and fit['on_missing_date_initials_fit'] == 'join_if_same_name':
                decided[m] = dict(key=tax_key, reason='tax_id_initials_fit_no_date', status='resolved')
            else:
                decided[m] = dict(key=f"{prefix[m]}review:{records[m]['source']}/{records[m]['ref']}",
                                  reason='tax_id_initials_fit_no_date_name_differs', status='ambiguous',
                                  base_key=tax_key)
                ctx['review'].append(dict(member=m, reason=decided[m]['reason'], tax_group=tax_key,
                                          name=records[m].get('name'), group=sorted(owners)))
        else:  # fit check switched off for this case: v2 behaviour without 13.3
            decided[m] = dict(key=tax_key, reason='tax_ok', status='resolved')
    # rule 2: records without a (owned) tax id join the tax group of a fitting record with same name + date
    if fit['infer_tax_from_name_birth']:
        index = defaultdict(set)
        for m, dec in decided.items():
            if dec['reason'] in ('tax_id_fit', 'tax_id_reassigned_by_fit'):
                tax = dec['key'].rsplit(':', 1)[1]
                index[(records[m]['broker'], base[m]['name_norm'], base[m]['birth_date'])].add((tax, m))
        for m, d in base.items():
            if (d['tax'] and decided[m]['reason'] != 'tax_id_not_owned') or not d['birth_date']:
                continue
            found = index.get((records[m]['broker'], d['name_norm'], d['birth_date']), set())
            taxes = sorted({t for t, _ in found})
            if len(taxes) != 1:
                continue
            prev = decided.get(m, {})
            decided[m] = dict(prev, key=prefix[m] + label + ':' + taxes[0],
                              reason='name_birth_matches_documented_record', status='resolved',
                              inferred_tax_id=dict(value=taxes[0], from_member=min(x for _, x in found),
                                                   rule_version=rule.stamp))
    _name_address_match(records, rule, base, decided, prefix, label)
    ctx['fit'] = decided
    return ctx


def _name_address_match(records, rule, base, decided, prefix, label):
    """13.5 rule 1: address confirms, never joins alone.

    A record without an owned tax id (none, invalid, or tax_id_not_owned) joins the customer of a
    documented record with full fit in the SAME broker when normalized name AND normalized address are
    equal and the birth dates do not conflict (absent is allowed; present must match). Exactly one
    candidate tax id is required, otherwise nothing happens.
    """
    addr = address_params(rule)
    if not (addr['enabled'] and addr['name_address_match']):
        return
    norm = {m: normalize_address(r.get('address'), rule) for m, r in records.items()}
    index = defaultdict(set)  # (broker, name_norm, address_norm) -> {(tax, member, birth)}
    for m, dec in decided.items():
        if dec['reason'] in ('tax_id_fit', 'tax_id_reassigned_by_fit') and norm[m]:
            tax = dec['key'].rsplit(':', 1)[1]
            index[(records[m]['broker'], base[m]['name_norm'], norm[m])].add((tax, m, base[m]['birth_date']))
    for m, d in sorted(base.items()):
        reason = decided.get(m, {}).get('reason')
        if not norm[m] or (d['tax'] and reason != 'tax_id_not_owned'):
            continue
        if reason == 'name_birth_matches_documented_record':
            continue
        found = index.get((records[m]['broker'], d['name_norm'], norm[m]), set())
        ok = {t for t, _, b in found if not d['birth_date'] or b == d['birth_date']}
        if len(ok) != 1:
            continue
        tax = ok.pop()
        decided[m] = dict(decided.get(m, {}), key=prefix[m] + label + ':' + tax, reason='name_address_match',
                          status='resolved', inferred_tax_id=dict(
                              value=tax, from_member=min(x for t, x, _ in found if t == tax),
                              rule_version=rule.stamp, via='name_address_match'))


def households(records, resolution, rule):
    """13.5 rule 3: household link (ontology, NOT identity). Distinct customers of the same broker that
    share a normalized address. same_name_household=True when two of them share a normalized name
    (risk of a reminder reaching the wrong relative). Never crosses brokers. [] when disabled."""
    addr = address_params(rule)
    if not (addr['enabled'] and addr['households']):
        return []
    by_place = defaultdict(lambda: defaultdict(set))  # (broker, address_norm) -> key -> members
    for m, key in resolution['by_member'].items():
        a = normalize_address(records[m].get('address'), rule)
        if a:
            by_place[(records[m]['broker'], a)][key].add(m)
    out = []
    for (broker, a), keys in sorted(by_place.items()):
        if len(keys) < 2:
            continue
        names = defaultdict(set)
        for key in keys:
            for m in resolution['groups'][key]:
                names[resolution['details'][m]['name_norm']].add(key)
        out.append(dict(broker=broker, address_norm=a, customer_keys=sorted(keys),
                        members={k: sorted(ms) for k, ms in sorted(keys.items())},
                        same_name_household=any(len(ks) > 1 for ks in names.values()),
                        same_names=sorted(n for n, ks in names.items() if len(ks) > 1)))
    return out


def customer_key(record, rule, context=None):
    d = key_detail(record, rule, context)
    return d['key'], d['reason']


def resolve(records, rule):
    """Group records. Returns dict(groups, by_member, details, outcome, review_queue, alerts, quality_flags, stamp)."""
    ctx = group_context(records, rule)
    fit_on = (rule.params.get('tax_id_fit') or {}).get('enabled')
    conflicts = ctx['conflicts']
    details = {m: key_detail(r, rule, ctx) for m, r in sorted(records.items())}
    groups = defaultdict(list)
    for member, d in details.items():
        groups[d['key']].append(member)
    tax_names = defaultdict(set)  # (broker, name_norm) that sit in a valid tax group
    for member, d in details.items():
        if d['reason'] == 'tax_ok':
            tax_names[(records[member]['broker'], d['name_norm'])].add(d['key'])
    outcome, review, alerts = {}, list(ctx['review']), []
    for member, d in details.items():
        broker = records[member]['broker']
        if d['tax_reason'] in ('placeholder', 'bad_check', 'bad_pattern'):
            alerts.append(dict(kind='tax_' + d['tax_reason'], member=member, raw=records[member].get('tax')))
        if fit_on and 'status' in d:
            status, reason = d['status'], d['reason']
        elif fit_on:
            status = 'unresolved' if d['reason'] == 'no_tax_no_birth_date' else 'resolved'
            reason = d['reason']
        elif d['reason'] == 'tax_id_shared_conflicting_identity':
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
        if d.get('quality_flag'):
            outcome[member]['quality_flag'] = d['quality_flag']
        if d.get('inferred_tax_id'):
            outcome[member]['inferred_tax_id'] = d['inferred_tax_id']
    return dict(groups=dict(groups), by_member={m: d['key'] for m, d in details.items()},
                details=details, outcome=outcome, review_queue=review, alerts=alerts,
                quality_flags=ctx['quality_flags'], stamp=rule.stamp)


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
                birth_date=row.get('birth_date'), kind=row.get('kind'), do_not_contact='', updated=as_of,
                address=row.get('address') or '')
        for row in _read_csv(root / 'fixtures/crm' / broker / as_of / 'contacts.csv'):
            records[f"crm/{broker}/{row['contact_id']}"] = dict(
                source='crm', broker=broker, ref=row['contact_id'], name=row['full_name'], tax=row['tax_id'],
                email=row['email'], phone=row['phone'], birth_date=_iso(row['birth_date']), kind=row['type'],
                do_not_contact=row['do_not_contact'], updated=row['updated_at'], address='')
    for row in _read_csv(root / 'fixtures/aurora' / as_of / 'pessoas.csv', ';'):
        broker, ref = row['corretora'], row['ref']
        records[f'aurora/{broker}/{ref}'] = dict(
            source='aurora', broker=broker, ref=ref, name=row['nome'], tax=row['documento'], email=row['email'],
            phone=row['telefone'], birth_date=_iso(row['data_nascimento']),
            kind='company' if row['tipo'] == 'PJ' else 'person', do_not_contact='', updated=as_of,
            address=row['endereco'])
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
