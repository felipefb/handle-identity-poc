"""Replay customer.key over the captures: baseline (lab_pristine) vs rule versions (lab).

Usage (from the repository root):
    python -I -X utf8 poc/replay/replay_identity.py --lab lab --pristine lab_pristine \
        --dates 2026-11-02 2026-11-09 --versions v1 v2 --out evidence

Writes evidence/replay_<version>.{json,md}, evidence/review_queue_<date>.json (active version),
evidence/identity/* (details) and poc/state/identity/<version>/ledger-<date>.json.
Deterministic: two runs give byte-identical files. A second concurrent run exits 75.
"""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import date, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]
SCRIPT_VERSION = 'replay_identity/1'
DATES = ('2026-11-02', '2026-11-09')


def log(**fields):
    print(json.dumps(fields, sort_keys=True), file=sys.stderr, flush=True)


def write_json(path, value):
    """Atomic write (tmp + os.replace), stable formatting."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    os.replace(tmp, path)


def write_text(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(text, encoding='utf-8', newline='\n')
    os.replace(tmp, path)


def lab_modules(lab):
    """Import the lab's rules.identity and cobro.pipeline (sys.path, because -I drops the script dir)."""
    lab = Path(lab).resolve()
    for p in (str(lab / 'cobro'), str(lab)):
        if p not in sys.path:
            sys.path.insert(0, p)
    from rules import identity
    import pipeline
    return identity, pipeline


def run_lake(root, query, as_of, version=None, broker=None):
    cmd = [sys.executable, '-I', '-X', 'utf8', str(Path(root) / 'lake/run.py'), query, '--as-of', as_of]
    if version:
        cmd += ['--rule-version', version]
    if broker:
        cmd += ['--broker', broker]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', check=True,
                         env=dict(os.environ, CUSTOMER_KEY_VERSION=''))
    return json.loads(out.stdout)


BASELINE_COBRO = r'''
import json, sys
from collections import Counter
sys.path.insert(0, sys.argv[1] + '/cobro')
from pipeline import build
b = build(sys.argv[1], sys.argv[2])
sizes = Counter(b['by_record'].values())
brokers = {}
for m, cid in b['by_record'].items():
    brokers.setdefault(cid, set()).add(m.split('/')[1])
print(json.dumps(dict(customers=len(b['customers']), by_record=b['by_record'],
    largest_group=max(sizes.values()), cross_broker=sum(len(v) > 1 for v in brokers.values()))))
'''


def baseline(pristine, as_of):
    """Original code. Run with -X utf8 (= container/Linux behaviour; plain Windows gives 58/59 mojibake)."""
    out = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', BASELINE_COBRO, str(pristine), as_of],
                         capture_output=True, text=True, encoding='utf-8', check=True)
    cobro = json.loads(out.stdout)
    lake_c = run_lake(pristine, 'weekly-customers.sql', as_of)
    rem = {b: run_lake(pristine, 'weekly-reminders.sql', as_of, broker=b)['drafts_allowed'] for b in ('alder', 'birch')}
    return cobro, dict(cobro_customers=cobro['customers'], lake_customers=lake_c['customers'],
                       reminders_alder=rem['alder'], reminders_birch=rem['birch'],
                       cross_broker_groups=cobro['cross_broker'], largest_group=cobro['largest_group'])


# ------------------------------------------------------------------ metrics helpers

def load_eval(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def score(pairs, by_record, relabel=False):
    """false_merge: different predicted same; false_split: same predicted different; missing: ref absent."""
    res = Counter()
    errors = []
    for p in pairs:
        expected = p['expected']
        if relabel and p.get('category') == 'relabel':
            expected = 'different'
        if expected not in ('same', 'different'):
            continue
        a, b = by_record.get(p['left']), by_record.get(p['right'])
        if a is None or b is None:
            res['missing'] += 1
            continue
        pred = 'same' if a == b else 'different'
        res['correct' if pred == expected else ('false_merge' if expected == 'different' else 'false_split')] += 1
        if pred != expected:
            errors.append(dict(left=p['left'], right=p['right'], expected=expected, predicted=pred,
                               category=p.get('category', 'original')))
    return dict(total=sum(res.values()), correct=res['correct'], false_merge=res['false_merge'],
                false_split=res['false_split'], missing=res['missing'], errors=errors)


def key_moves(lab, as_of):
    path = Path(lab) / 'fixtures/feed/key_moves.jsonl'
    rows = [json.loads(l) for l in path.read_text(encoding='utf-8').splitlines() if l.strip()] if path.exists() else []
    return {r['from_customer_id']: r['to_customer_id'] for r in rows if r['available_at'][:10] <= as_of}


def target_of(identity, ledger, cid, customers, moves):
    """-> (final_id or None, status). Without a ledger (baseline/v1) only key_moves can redirect."""
    if ledger is not None:
        final, status = identity.follow(ledger, cid)
        return (final, status) if final in customers else (None, status)
    if cid in customers:
        return cid, 'ok'
    seen = set()
    while cid in moves and cid not in seen:
        seen.add(cid)
        cid = moves[cid]
        if cid in customers:
            return cid, 'redirected'
    return None, 'unknown'


def link_report(identity, rows, kind, customers, ledger, moves, legacy_members, records):
    """Classify notes/drafts: ok / redirected / orphan / mislinked / alerted."""
    out, counts = [], Counter()
    for row in rows:
        final, status = target_of(identity, ledger, row['customer_id'], customers, moves)
        original = legacy_members.get(row['customer_id'], [])
        fingerprint = {(records[m]['ref'], identity.normalize_name(records[m]['name'], identity.load_rule(version='v1')))
                       for m in original if m in records}
        if final is None:
            cls = 'alerted' if status == 'retired' else 'orphan'
        else:
            members = customers[final]
            got = {(records[m]['ref'], identity.normalize_name(records[m]['name'], identity.load_rule(version='v1')))
                   for m in members}
            cls = 'mislinked' if original and not (fingerprint & got) else 'ok'
        counts[cls] += 1
        if cls == 'ok' and status == 'redirected':
            counts['redirected'] += 1
        out.append(dict(id=row['id'], customer_id=row['customer_id'], final=final, status=status, result=cls))
    summary = {k: counts[k] for k in ('ok', 'redirected', 'orphan', 'mislinked', 'alerted')}
    return dict(kind=kind, total=len(rows), **summary, rows=out)


def legacy_groups(identity, lab, dates):
    """DN-7 id -> members, at each date (the id a note/draft was written against)."""
    v1 = identity.load_rule(version='v1')
    found = {}
    for d in dates:
        res = identity.resolve(identity.party_records(lab, d), v1)
        for key, members in res['groups'].items():
            found.setdefault(identity.customer_id(key, members, v1), sorted(members))
    return found


# ------------------------------------------------------------------ 13.4 evidence

WATERFALL_STEPS = (
    ('baseline', 'baseline DN-7 (= v1)'),
    ('broker_scope', 'escopo por corretora'),
    ('valid_tax_id', 'documento valido (placeholder/digito errado = sem documento)'),
    ('name_birth_date', 'fallback por nome exige data de nascimento'),
    ('tax_id_fit', 'conferencia documento x nome/data (13.3)'),
    ('name_address', '+ nome+endereço (13.5)'),
)


def waterfall(identity, lab, as_of, version='v2'):
    """Customer count step by step from v1 to the target version, one parameter group at a time."""
    v1, target = identity.load_rule(version='v1'), identity.load_rule(version=version)
    t = target.params
    params = [dict(v1.params)]
    params.append(dict(params[-1], scope=t['scope']))
    params.append(dict(params[-1], tax_id=t['tax_id'], tax_label=t.get('tax_label', 'id')))
    params.append(dict(params[-1], name_fallback=t['name_fallback'], name_norm=t['name_norm'],
                       name_particles_kept=t.get('name_particles_kept', [])))
    addr = t.get('address')
    params.append(dict(t, address=dict(addr, enabled=False)) if addr else dict(t))
    params.append(dict(t))
    records = identity.party_records(lab, as_of)
    no_birth = {m for m, r in records.items() if not identity.normalize_birth_date(r.get('birth_date'))}
    rows, prev = [], None
    for (step_id, label), prm in zip(WATERFALL_STEPS, params):
        identity._check_params(step_id, prm)
        rule = identity.Rule('customer.key', step_id, prm, f'waterfall:{step_id}')
        res = identity.resolve(records, rule)
        part = {m: frozenset(ms) for ms in res['groups'].values() for m in ms}
        affected = sorted(m for m in part if prev is not None and part[m] != prev[m])
        rows.append(dict(step=step_id, label=label, customers=len(res['groups']),
                         delta=None if prev is None else len(res['groups']) - rows[-1]['customers'],
                         members_affected=len(affected), affected_without_birth_date=len(set(affected) & no_birth),
                         members=affected))
        prev = part
    return dict(as_of=as_of, version=version, rule_version=target.stamp, records=len(records),
                records_without_birth_date=len(no_birth), steps=rows)


def outcome_table(res, review):
    """Per-record outcome: automatic (by reason), split with quality flag, review, unresolved."""
    in_review = {r['member'] for r in review}
    table = Counter()
    for m, o in res['outcome'].items():
        if m in in_review:
            table['review'] += 1
        elif o['reason'] == 'tax_id_not_owned':  # still split; joined ones (rule 2, 13.5) count as automatic
            table['split_with_quality_flag'] += 1
        elif o['status'] == 'unresolved':
            table['unresolved'] += 1
        else:
            table['auto:' + o['reason']] += 1
    flags = Counter(o['quality_flag'] for o in res['outcome'].values() if o.get('quality_flag'))
    return dict(total=len(res['outcome']), categories=dict(sorted(table.items())),
                automatic=sum(v for k, v in table.items() if k.startswith('auto:')),
                split_with_quality_flag=table['split_with_quality_flag'], review=table['review'],
                unresolved=table['unresolved'], quality_flags=dict(sorted(flags.items())),
                inferred_tax_id=sum(1 for o in res['outcome'].values() if o.get('inferred_tax_id')))


def _deadline_passed(book, receipt, as_of):
    deadline = receipt.get('grace_end') or receipt.get('due_date')
    if not deadline:
        term = book['policies'][receipt['policy_id']]['term_start']
        deadline = (date.fromisoformat(term) + timedelta(days=30)).isoformat()
    return deadline < as_of


def reminders(lab, book, as_of, ledger, legacy_book=None):
    """Reminder precondition (same as lake weekly-reminders.sql) + Cobro gate, per broker.

    eligible: outstanding receipt > 0 past deadline; paused: desk note with a reminder.pause phrase;
    allowed = eligible - paused (must equal lake drafts_allowed); dnc_blocked: gate.check refuses;
    recipient_changed: contact differs from the one v1 would use for the same receipts;
    review: some member is in the review queue (ambiguous).
    """
    import gate
    from rules import identity
    seed = Path(lab) / 'cobro/seed'
    phrases = next(e['params']['note_phrases'] for e in
                   json.loads((Path(lab) / 'rules/registry.json').read_text(encoding='utf-8'))
                   if e['id'] == 'reminder.pause')
    notes = [n for n in json.loads((seed / 'notes.json').read_text(encoding='utf-8')) if n['date'] <= as_of]
    paused_ids = {identity.follow(ledger, n['customer_id'])[0] or n['customer_id'] for n in notes
                  if any(ph in n['text'].lower() for ph in phrases)}
    dnc = [r for r in json.loads((seed / 'do_not_contact.json').read_text(encoding='utf-8')) if r['date'] <= as_of]
    review = {m for c in book['customers'].values() for m, o in c.get('outcome', {}).items()
              if o['status'] == 'ambiguous'} if ledger else set()
    out = {}
    for broker in ('alder', 'birch'):
        due = defaultdict(list)
        for r in book['receipts'].values():
            if (r['broker'] == broker and r['status'] == 'outstanding' and r['amount'] > 0
                    and _deadline_passed(book, r, as_of)):
                due[r['customer_id']].append(r['receipt_id'])
        rows = []
        for cid in sorted(due):
            c = book['customers'][cid]
            members = sorted(f"{r['source']}/{r['broker']}/{r['ref']}" for r in c['records'])
            draft = dict(broker=broker, recipient=c['name'], customer_id=cid, to_record=members[0])
            ok, why = gate.check(draft, None, dnc, book)
            before = sorted({legacy_book['customers'][legacy_book['receipts'][x]['customer_id']]['contact']
                             for x in due[cid]}) if legacy_book else [c['contact']]
            rows.append(dict(customer_id=cid, name=c['name'], receipts=sorted(due[cid]), paused=cid in paused_ids,
                             dnc_blocked=not ok and 'do-not-contact' in why, contact=c['contact'],
                             contact_v1=before, recipient_changed=before != [c['contact']],
                             review=bool(set(members) & review)))
        allowed = [r for r in rows if not r['paused']]
        out[broker] = dict(eligible=len(rows), paused=len(rows) - len(allowed), allowed=len(allowed),
                           dnc_blocked=sum(r['dnc_blocked'] for r in allowed),
                           sendable=sum(not r['dnc_blocked'] and not r['review'] for r in allowed),
                           recipient_changed=sum(r['recipient_changed'] for r in allowed),
                           review=sum(r['review'] for r in allowed), customers=rows)
    return out


# ------------------------------------------------------------------ one (version, date) step

def step(lab, version, as_of, pristine_by_record, eval_orig, eval_ext, prev):
    identity, pipeline = lab_modules(lab)
    book = pipeline.build(lab, as_of, version)
    rule = identity.load_rule(version=version)
    records = identity.party_records(lab, as_of)
    res = identity.resolve(records, rule)
    ledger = book.get('ledger')
    customers = {cid: sorted(f"{r['source']}/{r['broker']}/{r['ref']}" for r in c['records'])
                 for cid, c in book['customers'].items()}
    lake_c = run_lake(lab, 'weekly-customers.sql', as_of, version)
    rem = {b: run_lake(lab, 'weekly-reminders.sql', as_of, version, b) for b in ('alder', 'birch')}
    stamps = {book['rule_version'], lake_c['rule_version'], rem['alder']['rule_version'], rem['birch']['rule_version']}
    cross = sum(len({m.split('/')[1] for m in ms}) > 1 for ms in customers.values())
    name_groups = sum(1 for k, ms in res['groups'].items() if len(ms) >= 2
                      and res['details'][ms[0]]['reason'] in ('name_only', 'name_birth_date'))
    statuses = Counter(o['status'] for o in res['outcome'].values())
    legacy = legacy_groups(identity, lab, [d for d in DATES if d <= as_of])
    moves = key_moves(lab, as_of)
    seed = Path(lab) / 'cobro/seed'
    notes = [n for n in json.loads((seed / 'notes.json').read_text(encoding='utf-8')) if n['date'] <= as_of]
    drafts = json.loads((seed / 'drafts.json').read_text(encoding='utf-8'))
    drafts = [d for d in drafts if d['created_at'] <= as_of]
    notes_rep = link_report(identity, notes, 'notes', customers, ledger, moves, legacy, records)
    drafts_rep = link_report(identity, drafts, 'drafts', customers, ledger, moves, legacy, records)
    ev = dict(original=score(eval_orig, book['by_record']), extended=score(eval_ext, book['by_record']),
              original_relabeled=score([dict(p, category='relabel') if (p['left'], p['right']) in RELABEL else p
                                        for p in eval_orig], book['by_record'], relabel=True))
    # ids that changed between dates (same key, different id) and members that moved
    ids_by_key = {res['details'][ms[0]]['key']: book['by_record'][ms[0]] for ms in res['groups'].values()}
    changed = moved = None
    if prev:
        changed = sorted(k for k, cid in ids_by_key.items() if k in prev['ids_by_key'] and prev['ids_by_key'][k] != cid)
        moved = sorted(m for m, cid in book['by_record'].items()
                       if m in prev['by_record'] and prev['by_record'][m] != cid)
    if version == 'v1':
        parity = book['by_record'] == pristine_by_record
    else:
        parity = None
    review = res['review_queue'] if rule.params.get('tax_id_conflict') or version != 'v1' else []
    legacy_book = pipeline.build(lab, as_of, 'v1') if version != 'v1' else None
    rem_impact = reminders(lab, book, as_of, ledger, legacy_book)
    for b in ('alder', 'birch'):
        if rem_impact[b]['allowed'] != rem[b]['drafts_allowed']:
            raise SystemExit(f'reminders {version} {as_of} {b}: Cobro {rem_impact[b]["allowed"]} != lake '
                             f'{rem[b]["drafts_allowed"]}')
    outcomes = outcome_table(res, review)
    wf = waterfall(identity, lab, as_of, version) if version != 'v1' else None
    homes = identity.households(records, res, rule)
    for h in homes:
        h['customer_ids'] = sorted({book['by_record'][m] for ms in h['members'].values() for m in ms})
    addr_on = identity.address_params(rule)['households']
    metrics = dict(
        rule_version=book['rule_version'], stamps_agree=len(stamps) == 1,
        cobro_customers=len(book['customers']), lake_customers=lake_c['customers'],
        reminders_alder=rem['alder']['drafts_allowed'], reminders_birch=rem['birch']['drafts_allowed'],
        cross_broker_groups=cross, largest_group=max(len(ms) for ms in customers.values()),
        name_only_groups=name_groups, outcome=dict(sorted(statuses.items())), review_queue=len(review),
        keys_with_changed_id=None if changed is None else len(changed),
        members_with_changed_id=None if moved is None else len(moved),
        notes={k: notes_rep[k] for k in ('total', 'ok', 'redirected', 'orphan', 'mislinked', 'alerted')},
        drafts={k: drafts_rep[k] for k in ('total', 'ok', 'redirected', 'orphan', 'mislinked', 'alerted')},
        eval={k: {x: v[x] for x in ('total', 'correct', 'false_merge', 'false_split', 'missing')} for k, v in ev.items()},
        parity_with_baseline=parity, outcomes={k: v for k, v in outcomes.items()},
        quality_flags=dict(Counter(f['flag'] for f in res.get('quality_flags', []))),
        reminders_impact={b: {k: v for k, v in rem_impact[b].items() if k != 'customers'} for b in rem_impact},
        waterfall=None if wf is None else [{k: v for k, v in r.items() if k != 'members'} for r in wf['steps']],
        records_without_birth_date=None if wf is None else wf['records_without_birth_date'],
        households=len(homes) if addr_on else None,
        same_name_households=sum(h['same_name_household'] for h in homes) if addr_on else None)
    groups = [dict(key=res['details'][ms[0]]['key'], customer_id=book['by_record'][ms[0]], members=ms,
                   outcome={m: res['outcome'][m] for m in ms}) for ms in res['groups'].values()]
    artifacts = dict(groups=sorted(groups, key=lambda g: g['key']), ledger=ledger,
                     alerts=dict(rule_version=book['rule_version'], identity=res['alerts'],
                                 ledger=(ledger or {}).get('alerts', []),
                                 notes=[r for r in notes_rep['rows'] if r['result'] != 'ok'],
                                 drafts=[r for r in drafts_rep['rows'] if r['result'] != 'ok']),
                     notes=notes_rep, drafts=drafts_rep, eval=ev,
                     review_queue=dict(rule_version=book['rule_version'], as_of=as_of, items=review),
                     changed=dict(keys=changed, members=moved),
                     quality_flags=dict(rule_version=book['rule_version'], as_of=as_of,
                                        note='Source data quality report (13.3 rule 3/4). Not a review queue.',
                                        items=res.get('quality_flags', [])),
                     reminders=dict(rule_version=book['rule_version'], as_of=as_of, brokers=rem_impact),
                     waterfall=wf,
                     households=dict(rule_version=book['rule_version'], as_of=as_of,
                                     note='Household link (13.5 rule 3): ontology link, NOT identity. Same broker '
                                          'only. same_name_household = reminder may reach the wrong relative.',
                                     items=homes),
                     records=[dict(member=m, key=res['details'][m]['key'], customer_id=book['by_record'][m],
                                   **res['outcome'][m]) for m in sorted(res['outcome'])])
    return metrics, artifacts, dict(ids_by_key=ids_by_key, by_record=book['by_record'])


RELABEL = {('brujula/birch/BI-18195', 'crm/birch/C-1773'), ('brujula/alder/AL-30461', 'crm/alder/C-9408')}

TABLE_ROWS = [
    ('Clientes Cobro', lambda m: m['cobro_customers']),
    ('Clientes lake weekly-customers', lambda m: m['lake_customers']),
    ('Lake weekly-reminders drafts_allowed alder/birch', lambda m: f"{m['reminders_alder']}/{m['reminders_birch']}"),
    ('Grupos cross-broker', lambda m: m['cross_broker_groups']),
    ('Maior grupo', lambda m: m['largest_group']),
]


def markdown(version, base, rows, compare=None, waterfall=None):
    lines = [f'# Replay customer.key {version}', '',
             f'Selo: `{rows[DATES[0]]["rule_version"]}`. "Antes" = codigo original (`lab_pristine`), '
             '"depois" = codigo novo com esta versao da regra.', '',
             '| Metrica | ' + ' | '.join(f'{d} antes | {d} depois' for d in rows) + ' |',
             '|---|' + '---|---|' * len(rows)]
    for label, get in TABLE_ROWS:
        lines.append(f'| {label} | ' + ' | '.join(f'{get(base[d])} | {get(rows[d])}' for d in rows) + ' |')
    extra = [
        ('Grupos unidos so por nome (>=2)', lambda m: m['name_only_groups']),
        ('Fila de revisao (ambiguous)', lambda m: m['review_queue']),
        ('Notas ok/redir/orfas/mal ligadas/alertadas',
         lambda m: '{ok}/{redirected}/{orphan}/{mislinked}/{alerted}'.format(**m['notes'])),
        ('Rascunhos ok/orfaos/mal ligados/alertados',
         lambda m: '{ok}/{orphan}/{mislinked}/{alerted}'.format(**m['drafts'])),
        ('Eval original falso merge/split', lambda m: '{false_merge}/{false_split}'.format(**m['eval']['original'])),
        ('Eval ampliado falso merge/split/ausente',
         lambda m: '{false_merge}/{false_split}/{missing}'.format(**m['eval']['extended'])),
        ('Membros com id diferente da data anterior', lambda m: m['members_with_changed_id']),
        ('Domicilios (mesma corretora, mesmo endereco, clientes distintos)',
         lambda m: '-' if m.get('households') is None else m['households']),
        ('Domicilios com mesmo nome (same_name_household)',
         lambda m: '-' if m.get('same_name_households') is None else m['same_name_households']),
    ]
    for label, get in extra:
        lines.append(f'| {label} | ' + ' | '.join(f'- | {get(rows[d])}' for d in rows) + ' |')
    if compare:
        lines += ['', '## Outcome por registro (antes = v1, que reproduz o codigo original; depois = ' + version + ')',
                  '', 'Automatico = agrupado sem humano (por motivo). Separado com flag = documento nao pertence ao '
                  'registro (`tax_id_not_owned`, relatorio de qualidade, nao fila). Revisao = fila humana.', '',
                  '| Categoria | ' + ' | '.join(f'{d} antes | {d} depois' for d in rows) + ' |',
                  '|---|' + '---|---|' * len(rows)]
        cats = sorted({k for d in rows for k in compare[d]['outcomes']['categories']}
                      | {k for d in rows for k in rows[d]['outcomes']['categories']})
        for label in ('automatic', 'split_with_quality_flag', 'review', 'unresolved', 'inferred_tax_id'):
            lines.append(f'| **{label}** | ' + ' | '.join(
                f"{compare[d]['outcomes'][label]} | {rows[d]['outcomes'][label]}" for d in rows) + ' |')
        for c in cats:
            if c.startswith('auto:'):
                lines.append(f'| {c} | ' + ' | '.join(
                    f"{compare[d]['outcomes']['categories'].get(c, 0)} | {rows[d]['outcomes']['categories'].get(c, 0)}"
                    for d in rows) + ' |')
        lines.append('| flags de qualidade | ' + ' | '.join(
            f"{compare[d]['outcomes']['quality_flags'] or '-'} | {rows[d]['outcomes']['quality_flags'] or '-'}"
            for d in rows) + ' |')
        lines += ['', '## Impacto nos lembretes (v1 x ' + version + ')', '',
                  'Permitidos = elegiveis menos pausa (igual ao lake `drafts_allowed`). Bloqueado DNC = o gate do '
                  'Cobro recusa. Destinatario alterado = contato diferente do que v1 usaria para os mesmos recibos. '
                  'Revisao = algum membro esta na fila.', '',
                  '| Data | Corretora | Elegiveis v1/' + version + ' | Pausa | Permitidos | Bloqueados DNC | '
                  'Destinatario alterado | Revisao | Enviaveis |', '|---|---|---|---|---|---|---|---|---|']
        for d in rows:
            for b in ('alder', 'birch'):
                a, z = compare[d]['reminders_impact'][b], rows[d]['reminders_impact'][b]
                lines.append(f"| {d} | {b} | {a['eligible']}/{z['eligible']} | {a['paused']}/{z['paused']} | "
                             f"{a['allowed']}/{z['allowed']} | {a['dnc_blocked']}/{z['dnc_blocked']} | "
                             f"{a['recipient_changed']}/{z['recipient_changed']} | {a['review']}/{z['review']} | "
                             f"{a['sendable']}/{z['sendable']} |")
    if waterfall:
        for d, wf in waterfall.items():
            lines += ['', f"## Decomposicao (waterfall) {d}: {wf['records']} registros, "
                      f"{wf['records_without_birth_date']} sem data de nascimento", '',
                      '| Passo | Clientes | Delta | Membros afetados | Afetados sem data | Exemplos |',
                      '|---|---|---|---|---|---|']
            for r in wf['steps']:
                sample = ', '.join(r['members'][:6]) + (' ...' if len(r['members']) > 6 else '')
                lines.append(f"| {r['label']} | {r['customers']} | {'' if r['delta'] is None else r['delta']} | "
                             f"{r['members_affected']} | {r['affected_without_birth_date']} | {sample} |")
            lines.append('')
            lines.append('Lista completa de membros por passo: `replay_' + version + '.json` -> `waterfall`.')
    return '\n'.join(lines) + '\n'


def acquire_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        age = time.time() - path.stat().st_mtime
        if age > 600:
            log(event='stale_lock_removed', path=str(path), age_s=int(age))
            path.unlink()
            return acquire_lock(path)
        log(event='locked', path=str(path))
        raise SystemExit(75)
    os.write(fd, json.dumps(dict(pid=os.getpid())).encode())
    os.close(fd)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--lab', type=Path, default=REPO / 'lab')
    ap.add_argument('--pristine', type=Path, default=REPO / 'lab_pristine')
    ap.add_argument('--dates', nargs='+', default=list(DATES))
    ap.add_argument('--versions', nargs='+', default=['v1', 'v2'])
    ap.add_argument('--out', type=Path, default=REPO / 'evidence')
    ap.add_argument('--state', type=Path, default=REPO / 'poc/state/identity')
    ap.add_argument('--eval-extended', type=Path, default=REPO / 'poc/eval/eval_extended.csv')
    args = ap.parse_args(argv)
    lab, pristine = args.lab.resolve(), args.pristine.resolve()
    identity, _ = lab_modules(lab)
    detail = args.out / 'identity'
    lock = detail / '.lock'
    acquire_lock(lock)
    try:
        eval_orig = load_eval(lab / 'design-note/eval_sample.csv')
        eval_ext = load_eval(args.eval_extended)
        base, base_by = {}, {}
        for d in args.dates:
            t = time.perf_counter()
            cobro, base[d] = baseline(pristine, d)
            base_by[d] = cobro['by_record']
            base[d]['eval_original'] = {k: v for k, v in score(eval_orig, cobro['by_record']).items() if k != 'errors'}
            log(step='baseline', date=d, ms=int((time.perf_counter() - t) * 1000), counts=base[d])
        active = identity.load_rule().version
        summary = dict(script=SCRIPT_VERSION, baseline=base, versions={})
        run = dict(script=SCRIPT_VERSION, inputs={d: identity.input_files(lab, d) for d in args.dates}, rules={})
        for v in args.versions:
            rule = identity.load_rule(version=v)
            run['rules'][v] = rule.stamp
            rows, prev, waterfalls = {}, None, {}
            for d in args.dates:
                t = time.perf_counter()
                metrics, art, prev = step(lab, v, d, base_by[d], eval_orig, eval_ext, prev)
                rows[d] = metrics
                if art['waterfall']:
                    waterfalls[d] = art['waterfall']
                for name in ('groups', 'alerts', 'notes', 'drafts', 'eval', 'review_queue', 'changed',
                             'quality_flags', 'reminders', 'waterfall', 'records', 'households'):
                    if name == 'groups':
                        write_text(detail / f'groups-{v}-{d}.jsonl',
                                   ''.join(json.dumps(g, ensure_ascii=False, sort_keys=True) + '\n'
                                           for g in art['groups']))
                    else:
                        write_json(detail / f'{name}-{v}-{d}.json', art[name])
                if art['ledger'] is not None:
                    write_json(detail / f'ledger-{v}-{d}.json', art['ledger'])
                    write_json(args.state / v / f'ledger-{d}.json', art['ledger'])
                if v == active:
                    write_json(args.out / f'review_queue_{d}.json', art['review_queue'])
                    write_json(args.out / f'quality_flags_{d}.json', art['quality_flags'])
                    write_json(args.out / f'households_{d}.json', art['households'])
                log(step='version', version=v, date=d, ms=int((time.perf_counter() - t) * 1000),
                    counts=dict(cobro=metrics['cobro_customers'], lake=metrics['lake_customers']))
            compare = summary['versions'].get('v1') if v != 'v1' else None
            report = dict(rule_version=rows[args.dates[0]]['rule_version'], version=v, dates=args.dates,
                          before=base, after=rows, waterfall=waterfalls or None,
                          compared_to_v1=None if compare is None else {
                              d: dict(outcomes=compare[d]['outcomes'], reminders_impact=compare[d]['reminders_impact'])
                              for d in args.dates})
            write_json(args.out / f'replay_{v}.json', report)
            write_text(args.out / f'replay_{v}.md', markdown(v, base, rows, compare, waterfalls))
            summary['versions'][v] = rows
        key_src = json.dumps([run['rules'], run['inputs'], SCRIPT_VERSION], sort_keys=True)
        run['idempotency_key'] = sha256(key_src.encode()).hexdigest()
        summary['idempotency_key'] = run['idempotency_key']
        write_json(detail / 'run.json', run)
        write_json(detail / 'summary.json', summary)
        write_text(detail / 'summary.md', ''.join(markdown(v, base, summary['versions'][v]) + '\n'
                                                  for v in args.versions))
        print(json.dumps(dict(ok=True, idempotency_key=run['idempotency_key'],
                              outputs=[f'replay_{v}.json' for v in args.versions])))
    finally:
        lock.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
