"""Regression checks for customer.key. Run from the repo root:
    python -I -X utf8 -m unittest discover -s poc/tests -v
"""
from decimal import Decimal
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
LAB = REPO / 'lab'
PRISTINE = REPO / 'lab_pristine'
DATES = ('2026-11-02', '2026-11-09')
sys.path[:0] = [str(LAB / 'cobro'), str(LAB), str(REPO / 'poc/replay'), str(REPO / 'poc')]

from rules import identity  # noqa: E402
import pipeline  # noqa: E402
import replay_identity as replay  # noqa: E402

GOLDEN = json.loads((REPO / 'poc/checks/expected_identity.json').read_text(encoding='utf-8'))
TMP = os.environ.get('TMP') or None


def lake(query, as_of, version, broker=None):
    return replay.run_lake(LAB, query, as_of, version, broker)


class GoldenCounts(unittest.TestCase):
    def test_golden_counts_both_dates(self):
        for v in ('v1', 'v2'):
            for d in DATES:
                g = GOLDEN['versions'][v][d]
                book = pipeline.build(LAB, d, v)
                with self.subTest(version=v, date=d):
                    self.assertEqual(len(book['customers']), g['cobro_customers'])
                    self.assertEqual(book['rule_version'], g['rule_version'])

    def test_baseline_and_v1_numbers(self):
        self.assertEqual([GOLDEN['baseline'][d]['cobro_customers'] for d in DATES], [57, 58])
        self.assertEqual([GOLDEN['baseline'][d]['lake_customers'] for d in DATES], [64, 65])
        self.assertEqual([GOLDEN['versions']['v1'][d]['cobro_customers'] for d in DATES], [57, 58])


class Parity(unittest.TestCase):
    def test_T1_v1_equals_original_dn7(self):
        code = ('import sys,json; sys.path.insert(0, sys.argv[1] + "/cobro"); from pipeline import build; '
                'print(json.dumps(build(sys.argv[1], sys.argv[2])["by_record"]))')
        for d in DATES:
            out = subprocess.run([sys.executable, '-I', '-X', 'utf8', '-c', code, str(PRISTINE), d],
                                 capture_output=True, text=True, encoding='utf-8', check=True)
            original = json.loads(out.stdout)
            self.assertEqual(pipeline.build(LAB, d, 'v1')['by_record'], original)
            self.assertEqual(len(original), 146)

    def test_T5_cobro_equals_lake(self):
        for v in ('v1', 'v2'):
            for d in DATES:
                with self.subTest(version=v, date=d):
                    book = pipeline.build(LAB, d, v)
                    row = lake('weekly-customers.sql', d, v)
                    self.assertEqual(len(book['customers']), row['customers'])
                    self.assertEqual(book['rule_version'], row['rule_version'])

    def test_T16_v1_reminders_equal_baseline(self):
        got = [(lake('weekly-reminders.sql', d, 'v1', 'alder')['drafts_allowed'],
                lake('weekly-reminders.sql', d, 'v1', 'birch')['drafts_allowed']) for d in DATES]
        self.assertEqual(got, [(13, 13), (14, 16)])


class Rule(unittest.TestCase):
    v1 = identity.load_rule(version='v1')
    v2 = identity.load_rule(version='v2')

    def test_T2_normalize_name(self):
        cases = {'R. Moreira Lopes': 'lopes moreira r', 'M. de la Cruz Ortega': 'cruz de la m ortega',
                 'Sofía Castillo Mora': 'castillo mora sofia', 'Oficina Horizonte Serviços': 'horizonte oficina servicos',
                 'DÍAZ FERRER, Valeria': 'diaz ferrer valeria'}
        for raw, want in cases.items():
            self.assertEqual(identity.normalize_name(raw, self.v2), want)
        for d in DATES:
            for r in identity.party_records(LAB, d).values():
                self.assertEqual(identity.normalize_name(r['name'], self.v1), identity.normalize_name(r['name'], self.v2))

    def test_T3_validate_tax_id(self):
        v = lambda raw: identity.validate_tax_id(identity.normalize_tax_id(raw, self.v2), self.v2)
        self.assertEqual(v('XX000000L'), ('', 'placeholder'))
        self.assertEqual(v('MA830719L'), ('', 'bad_check'))
        self.assertEqual(v('ML830719L'), ('ML830719L', 'ok'))
        self.assertEqual(v(' ml-830719-l '), ('ML830719L', 'ok'))
        self.assertEqual(v(''), ('', 'empty'))
        self.assertEqual(v(None), ('', 'empty'))

    def test_T4_customer_key(self):
        rec = dict(source='brujula', broker='alder', ref='AL-50939', tax='', name='Carlos Medina Torres',
                   birth_date='1960-01-26')
        self.assertEqual(identity.customer_key(rec, self.v2)[0], 'alder|name:carlos medina torres|1960-01-26')
        self.assertEqual(identity.customer_key(dict(rec, birth_date=''), self.v2)[0], 'alder|solo:brujula/AL-50939')
        self.assertEqual(identity.customer_key(dict(rec, tax='ML830719L'), self.v2)[0], 'alder|tax:ML830719L')
        self.assertEqual(identity.customer_key(dict(rec, tax='XX000000L'), self.v1)[0], 'id:XX000000L')

    def test_T13_stamp_changes_with_params(self):
        entries = json.loads((LAB / 'rules/registry.json').read_text(encoding='utf-8'))
        entries[0]['versions']['v2']['name_fallback']['requires_birth_date'] = False
        with tempfile.TemporaryDirectory(dir=TMP) as t:
            path = Path(t) / 'registry.json'
            path.write_text(json.dumps(entries), encoding='utf-8')
            edited = identity.load_rule(path, version='v2')
        self.assertEqual(edited.version, 'v2')
        self.assertNotEqual(edited.stamp, self.v2.stamp)

    def test_T14_invalid_registry_fails_loud(self):
        entries = json.loads((LAB / 'rules/registry.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory(dir=TMP) as t:
            path = Path(t) / 'registry.json'
            with self.assertRaises(ValueError):
                identity.load_rule(LAB / 'rules/registry.json', version='v9')
            bad = json.loads(json.dumps(entries))
            bad[0]['versions']['v2']['scopee'] = 'broker'
            path.write_text(json.dumps(bad), encoding='utf-8')
            with self.assertRaises(ValueError):
                identity.load_rule(path, version='v2')

    def test_T15_utf8_no_mojibake(self):
        for d in DATES:
            for r in identity.party_records(LAB, d).values():
                self.assertNotIn('Ã', r['name'])


class Groups(unittest.TestCase):
    def test_T6_T8_no_cross_broker_no_placeholder_group(self):
        for d in DATES:
            res = identity.resolve(identity.party_records(LAB, d), identity.load_rule(version='v2'))
            for key, members in res['groups'].items():
                self.assertEqual(len({m.split('/')[1] for m in members}), 1, key)
                self.assertNotIn('XX000000L', key)
            self.assertEqual(max(len(m) for m in res['groups'].values()), GOLDEN['versions']['v2'][d]['largest_group'])

    def test_T7_carlos_split_only_in_v2(self):
        for d in DATES:
            v1 = pipeline.build(LAB, d, 'v1')['by_record']
            v2 = pipeline.build(LAB, d, 'v2')['by_record']
            self.assertEqual(v1['brujula/alder/AL-50939'], v1['brujula/alder/AL-64524'])
            self.assertNotEqual(v2['brujula/alder/AL-50939'], v2['brujula/alder/AL-64524'])



class TaxIdFit(unittest.TestCase):
    """Addendum 13.3: tax id checked against name initials and birth date, inside one broker."""
    v2 = identity.load_rule(version='v2')

    @classmethod
    def setUpClass(cls):
        cls.res = {d: identity.resolve(identity.party_records(LAB, d), cls.v2) for d in DATES}

    def same(self, d, a, b):
        return self.res[d]['by_member'][a] == self.res[d]['by_member'][b]

    def reason(self, d, m):
        return self.res[d]['outcome'][m]['reason']

    def test_initials(self):
        rec = lambda name, kind='person': dict(name=name, kind=kind)
        cases = {'Hugo Fuentes Vidal': 'FV', 'FUENTES VIDAL, Hugo': 'FV', 'DA COSTA LIMA, João Pedro': 'CL',
                 'João Pedro da Costa Lima': 'CL', 'M. de la Cruz Ortega': 'CO', 'Beatriz Oliveira': 'OX',
                 'D. Cabrera Paz': 'CP', 'Ana Paula Ribeiro Silva': 'RS'}
        for name, want in cases.items():
            self.assertEqual(identity.expected_initials(rec(name), self.v2), want, name)
        self.assertEqual(identity.expected_initials(rec('Talleres del Arrayán', 'company'), self.v2), 'TA')
        self.assertEqual(identity.tax_fit('FV820830O', dict(name='Hugo Fuentes Vidal', birth_date='1982-08-30'),
                                          self.v2), (True, True))
        self.assertEqual(identity.tax_fit('FV820830O', dict(name='Elena Navarro Gil', birth_date=None), self.v2),
                         (False, None))

    def test_rule1_full_fit_hugo_daniel(self):
        for d in DATES:
            self.assertTrue(self.same(d, 'brujula/alder/AL-21609', 'crm/alder/C-9408'))
            self.assertTrue(self.same(d, 'brujula/birch/BI-57822', 'crm/birch/C-1773'))
            self.assertEqual(self.reason(d, 'crm/alder/C-9408'), 'tax_id_fit')

    def test_rule2_inferred_tax_id_andres_joao_pedro(self):
        for d in DATES:
            records = identity.party_records(LAB, d)
            o = self.res[d]['outcome']['brujula/alder/AL-41588']  # Andrés: placeholder XX000000L
            self.assertEqual(o['reason'], 'name_birth_matches_documented_record')
            self.assertEqual(o['inferred_tax_id']['value'], 'PS890714M')
            self.assertEqual(o['inferred_tax_id']['from_member'], 'crm/alder/C-3007')
            self.assertEqual(o['inferred_tax_id']['rule_version'], self.v2.stamp)
            self.assertEqual(records['brujula/alder/AL-41588']['tax'], 'XX000000L')  # raw field untouched
            self.assertTrue(self.same(d, 'brujula/alder/AL-41588', 'crm/alder/C-3007'))
            self.assertTrue(self.same(d, 'aurora/alder/CLI-561732', 'crm/alder/C-3007'))
            # João Pedro: one customer per broker, each with the tax id of its own broker
            self.assertTrue(self.same(d, 'brujula/alder/AL-44482', 'crm/alder/C-9451'))
            self.assertTrue(self.same(d, 'brujula/birch/BI-41846', 'crm/birch/C-6974'))
            self.assertFalse(self.same(d, 'brujula/alder/AL-44482', 'brujula/birch/BI-41846'))
            for m in ('brujula/alder/AL-44482', 'brujula/birch/BI-41846'):
                self.assertEqual(self.res[d]['outcome'][m]['inferred_tax_id']['value'], 'CL780624F')
                self.assertEqual(records[m]['tax'], '')

    def test_rule3_not_owned_clara_elena_sergio(self):
        for d in DATES:
            res = self.res[d]
            flagged = {f['member'] for f in res['quality_flags'] if f['flag'] == 'tax_id_not_owned'}
            self.assertEqual(flagged, {'brujula/birch/BI-18195', 'brujula/alder/AL-30461', 'aurora/birch/CLI-692775'})
            self.assertFalse(flagged & {r['member'] for r in res['review_queue']})
            self.assertFalse(self.same(d, 'brujula/birch/BI-18195', 'crm/birch/C-1773'))       # Clara vs Daniel
            self.assertFalse(self.same(d, 'brujula/alder/AL-30461', 'brujula/alder/AL-21609'))  # Elena vs Hugo
            self.assertFalse(self.same(d, 'aurora/birch/CLI-692775', 'aurora/birch/CLI-974557'))  # Sergio vs Felipe
            for m in ('brujula/birch/BI-18195', 'brujula/alder/AL-30461'):  # joined later by 13.5 (name+address)
                self.assertEqual((res['outcome'][m]['status'], res['outcome'][m]['reason']),
                                 ('resolved', 'name_address_match'))
                self.assertEqual(res['outcome'][m]['quality_flag'], 'tax_id_not_owned')
            # Sergio has a birth date: without the foreign tax id, rule 2 finds his own (LO770131J)
            self.assertTrue(self.same(d, 'aurora/birch/CLI-692775', 'brujula/birch/BI-35691'))
            self.assertEqual(res['outcome']['aurora/birch/CLI-692775']['quality_flag'], 'tax_id_not_owned')
            on_disk = json.loads((REPO / f'evidence/quality_flags_{d}.json').read_text(encoding='utf-8'))
            self.assertEqual({i['member'] for i in on_disk['items'] if i['flag'] == 'tax_id_not_owned'}, flagged)

    def test_rule4_reassigned_both_carlos(self):
        for d in DATES:
            self.assertEqual(self.reason(d, 'crm/alder/C-9759'), 'tax_id_reassigned_by_fit')
            self.assertTrue(self.same(d, 'crm/alder/C-9759', 'aurora/alder/CLI-324848'))   # 1960 -> MT600126Q
            self.assertTrue(self.same(d, 'brujula/alder/AL-64524', 'aurora/alder/CLI-964112'))  # 1991 -> MT9110036
            self.assertTrue(self.same(d, 'brujula/alder/AL-50939', 'aurora/alder/CLI-324848'))
            self.assertFalse(self.same(d, 'brujula/alder/AL-50939', 'brujula/alder/AL-64524'))
            self.assertEqual(identity.party_records(LAB, d)['crm/alder/C-9759']['tax'], 'MT9110036')

    def test_rule5_valeria_aurora_without_date(self):
        for d in DATES:
            self.assertEqual(self.reason(d, 'aurora/alder/CLI-652492'), 'tax_id_initials_fit_no_date')
            self.assertTrue(self.same(d, 'aurora/alder/CLI-652492', 'brujula/alder/AL-17958'))

    def test_rule6_valeria_ana_paula_crm(self):
        """In the lab data both CRM records have an alternative tax id with full fit, so rule 4 applies.
        Rule 6 (review) is shown by removing that alternative."""
        for d in DATES:
            self.assertTrue(self.same(d, 'crm/alder/C-7845', 'crm/alder/C-6350'))        # Valeria 1994 -> DF940302G
            self.assertTrue(self.same(d, 'crm/birch/C-1096', 'aurora/birch/CLI-297293'))  # Ana Paula 1957 -> RS570816F
            self.assertEqual(self.res[d]['review_queue'], [])
            records = identity.party_records(LAB, d)
            for member, alt in (('crm/alder/C-7845', 'DF940302G'), ('crm/birch/C-1096', 'RS570816F')):
                trimmed = {m: r for m, r in records.items() if identity.normalize_tax_id(r['tax'], self.v2) != alt}
                res = identity.resolve(trimmed, self.v2)
                self.assertEqual((res['outcome'][member]['status'], res['outcome'][member]['reason']),
                                 ('ambiguous', 'tax_id_date_conflict'))
                self.assertEqual([r['member'] for r in res['review_queue']], [member])

    def test_review_queue_only_rule6_and_raw_fields_untouched(self):
        import copy
        for d in DATES:
            records = identity.party_records(LAB, d)
            before = copy.deepcopy(records)
            res = identity.resolve(records, self.v2)
            self.assertEqual(records, before)
            self.assertTrue(all(r['reason'] == 'tax_id_date_conflict' for r in res['review_queue']))
            on_disk = json.loads((REPO / f'evidence/review_queue_{d}.json').read_text(encoding='utf-8'))
            self.assertEqual(len(on_disk['items']), len(res['review_queue']))

    def test_lake_uses_the_same_fit_decisions(self):
        import sqlite3
        sys.path.insert(0, str(LAB / 'lake'))
        import run as lake_run
        for d in DATES:
            with sqlite3.connect(':memory:') as db:
                db.row_factory = sqlite3.Row
                lake_run.load(db, d, self.v2)
                keys = dict(db.execute('SELECT member_key, customer_key(source, broker, ref, tax_id, name, '
                                       'birth_date) FROM people').fetchall())
            self.assertEqual(keys, self.res[d]['by_member'])

    def test_v1_has_no_fit_effects(self):
        v1 = identity.load_rule(version='v1')
        for d in DATES:
            res = identity.resolve(identity.party_records(LAB, d), v1)
            self.assertEqual(res['quality_flags'], [])
            self.assertFalse(any(o.get('inferred_tax_id') for o in res['outcome'].values()))


class NameAddress(unittest.TestCase):
    """Addendum 13.5: address confirms a fitting tax id, never joins alone; households never cross brokers."""
    v2 = identity.load_rule(version='v2')

    @classmethod
    def setUpClass(cls):
        cls.recs = {d: identity.party_records(LAB, d) for d in DATES}
        cls.res = {d: identity.resolve(cls.recs[d], cls.v2) for d in DATES}

    def same(self, d, a, b):
        return self.res[d]['by_member'][a] == self.res[d]['by_member'][b]

    def test_normalize_address(self):
        self.assertEqual(identity.normalize_address('  Calle  del Olmo 135,Barrio Las BRISAS. ', self.v2),
                         'calle del olmo 135 barrio las brisas')
        self.assertEqual(identity.normalize_address('Rua São João, 7', self.v2), 'rua sao joao 7')
        self.assertEqual(identity.normalize_address(None, self.v2), '')

    def test_clara_and_elena_resolved_by_name_address(self):
        cases = (('brujula/birch/BI-18195', 'aurora/birch/CLI-632100', 'AM860504Q'),
                 ('brujula/alder/AL-30461', 'aurora/alder/CLI-226122', 'NG850519U'))
        for d in DATES:
            for member, owner, tax in cases:
                o = self.res[d]['outcome'][member]
                self.assertEqual((o['status'], o['reason']), ('resolved', 'name_address_match'))
                self.assertEqual(o['quality_flag'], 'tax_id_not_owned')  # flag kept
                self.assertEqual(o['inferred_tax_id'], dict(value=tax, from_member=owner,
                                                            rule_version=self.v2.stamp, via='name_address_match'))
                self.assertTrue(self.same(d, member, owner))
                self.assertNotEqual(self.recs[d][member]['tax'], tax)  # raw field untouched
            flagged = {f['member'] for f in self.res[d]['quality_flags'] if f['flag'] == 'tax_id_not_owned'}
            self.assertTrue({m for m, _, _ in cases} <= flagged)

    def test_same_address_conflicting_dates_never_merged(self):
        pairs = (('aurora/alder/CLI-324848', 'aurora/alder/CLI-964112'),   # Carlos 1960 / 1991, La Huerta 491
                 ('brujula/alder/AL-50939', 'brujula/alder/AL-64524'),
                 ('brujula/alder/AL-17958', 'aurora/alder/CLI-743560'),    # Valeria 1981 / 1994, La Huerta 122
                 ('aurora/birch/CLI-297293', 'aurora/birch/CLI-169304'),   # Ana Paula 1957 / 1989, Amendoeiras 619
                 ('brujula/birch/BI-77546', 'aurora/birch/CLI-169304'))
        for d in DATES:
            for a, b in pairs:
                with self.subTest(date=d, pair=(a, b)):
                    self.assertEqual(identity.normalize_address(self.recs[d][a]['address'], self.v2),
                                     identity.normalize_address(self.recs[d][b]['address'], self.v2))
                    self.assertFalse(self.same(d, a, b))

    def test_address_alone_never_joins(self):
        """Without a full-fit documented anchor (or with a date conflict) the address does nothing."""
        for d in DATES:
            rec = dict(self.recs[d]['brujula/birch/BI-18195'])
            extra = {'brujula/birch/X-1': dict(rec, ref='X-1', tax='', birth_date='1970-01-01'),   # date conflicts
                     'brujula/birch/X-2': dict(rec, ref='X-2', tax='', name='Outra Pessoa Qualquer')}  # other name
            res = identity.resolve(dict(self.recs[d], **extra), self.v2)
            for m in extra:
                self.assertNotEqual(res['outcome'][m]['reason'], 'name_address_match')
                self.assertNotEqual(res['by_member'][m], res['by_member']['aurora/birch/CLI-632100'])

    def test_households_never_cross_brokers(self):
        for d in DATES:
            homes = identity.households(self.recs[d], self.res[d], self.v2)
            self.assertTrue(homes)
            for h in homes:
                brokers = {m.split('/')[1] for ms in h['members'].values() for m in ms}
                self.assertEqual(brokers, {h['broker']})
                self.assertGreaterEqual(len(h['customer_keys']), 2)
                self.assertTrue(all(k.startswith(h['broker'] + '|') for k in h['customer_keys']))
            # 'calle la huerta 311 vila do porto' exists in both brokers: two households, never one
            huerta = [h for h in homes if h['address_norm'] == 'calle la huerta 311 vila do porto']
            self.assertEqual(sorted(h['broker'] for h in huerta), ['alder', 'birch'])
            same_name = {h['address_norm'] for h in homes if h['same_name_household']}
            self.assertTrue({'calle la huerta 491 bairro santa lume', 'calle la huerta 122 bairro santa lume',
                             'rua das amendoeiras 619 barrio las brisas'} <= same_name)
            on_disk = json.loads((REPO / f'evidence/households_{d}.json').read_text(encoding='utf-8'))
            self.assertEqual(len(on_disk['items']), GOLDEN['versions']['v2'][d]['households'])
            self.assertEqual(sum(h['same_name_household'] for h in on_disk['items']),
                             GOLDEN['versions']['v2'][d]['same_name_households'])

    def test_v1_ignores_address(self):
        v1 = identity.load_rule(version='v1')
        for d in DATES:
            res = identity.resolve(self.recs[d], v1)
            self.assertFalse(any(o['reason'] == 'name_address_match' for o in res['outcome'].values()))
            self.assertEqual(identity.households(self.recs[d], res, v1), [])


class Ledger(unittest.TestCase):
    rule = identity.load_rule(version='v2')

    def test_T9_stable_ids_never_reassigned(self):
        a = identity.ledger_for(LAB, DATES[0], self.rule)
        b = identity.ledger_for(LAB, DATES[1], self.rule)
        for key, cid in a['ids'].items():
            self.assertEqual(b['ids'][key], cid)
        self.assertEqual(b['ids']['alder|tax:AR800406U'], a['ids']['alder|tax:AR800406U'])

    def test_ledger_recompute_is_byte_identical(self):
        for d in DATES:
            on_disk = (REPO / f'poc/state/identity/v2/ledger-{d}.json').read_bytes()
            again = json.dumps(identity.ledger_for(LAB, d, self.rule), ensure_ascii=False, indent=2,
                               sort_keys=True) + '\n'
            self.assertEqual(sha256(again.encode()).hexdigest(), sha256(on_disk).hexdigest())

    def test_T10_notes_v2(self):
        ledger = identity.ledger_for(LAB, DATES[1], self.rule)
        notes = {n['id']: n for n in json.loads((LAB / 'cobro/seed/notes.json').read_text(encoding='utf-8'))}
        for nid in ('NOTE-101', 'NOTE-102', 'NOTE-104', 'NOTE-105'):
            self.assertIn(identity.follow(ledger, notes[nid]['customer_id'])[0], ledger['live'], nid)
        self.assertEqual(identity.follow(ledger, notes['NOTE-103']['customer_id']), (None, 'retired'))
        retired = ledger['retired'][ledger['redirects']['customer-e1befcaf629b']['to']]
        self.assertEqual(retired['reason'], 'identity_changed')

    def test_T11_key_moves_agree(self):
        ledger = identity.ledger_for(LAB, DATES[1], self.rule)
        self.assertEqual(identity.follow(ledger, 'customer-9de28e9cff9c')[0],
                         identity.follow(ledger, 'customer-8359a1bdabf8')[0])
        self.assertFalse([a for a in ledger['alerts'] if a['kind'] == 'feed_conflict'])


class BrokerNotesSurviveRefresh(unittest.TestCase):
    def test_notes_survive_refresh_and_orphans_are_visible(self):
        import app
        from storage import State
        with tempfile.TemporaryDirectory(dir=TMP) as t:
            state = State(Path(t) / 'state.sqlite', LAB)
            try:
                book = state.book()
                cid = app.note_target(book, {'customer_id': 'customer-9de28e9cff9c'})[0]
                state.put('notes', 'note-test', dict(id='note-test', customer_id=cid, text='call after 16h',
                                                     author='Broker staff', date=book['as_of']))
                state.refresh('2026-11-09')
                book = state.book()
                for nid in ('note-test', 'NOTE-101', 'NOTE-102', 'NOTE-104', 'NOTE-105'):
                    note = state.get('notes', nid) or next(n for n in state.all('notes') if n['id'] == nid)
                    self.assertIn(app.note_target(book, note)[0], book['customers'], nid)
                self.assertEqual(app.note_target(book, state.get('notes', 'note-test'))[0], cid)
                self.assertEqual([n['id'] for n in app.orphan_notes(state, book)], ['NOTE-103'])
            finally:
                state.db.close()


class DoNotContactByStableId(unittest.TestCase):
    """D10 #1: the gate also blocks by stable id (v2); v1 behaviour is unchanged."""

    def blocked(self, version):
        import gate
        dnc = json.loads((LAB / 'cobro/seed/do_not_contact.json').read_text(encoding='utf-8'))
        drafts = json.loads((LAB / 'cobro/seed/drafts.json').read_text(encoding='utf-8'))
        book = pipeline.build(LAB, DATES[1], version)
        return sorted(d['id'] for d in drafts if not gate.check(d, None, dnc, book)[0])

    def test_v1_unchanged(self):
        self.assertEqual(self.blocked('v1'), ['DR-211', 'DR-228'])

    def test_v2_blocks_renata_and_crm_flag(self):
        self.assertEqual(self.blocked('v2'), ['DR-210', 'DR-211', 'DR-217', 'DR-228'])


class Money(unittest.TestCase):
    def test_brl_decimal_comma_parsed(self):
        self.assertEqual(pipeline.decimal_text('1.234,56', True), 1234.56)
        self.assertEqual(pipeline.decimal_text('-85,00', True), -85.0)
        from trace import to_decimal
        self.assertEqual(to_decimal('1.234,56', True), Decimal('1234.56'))
        self.assertEqual(to_decimal('0,1', True) + to_decimal('0,2', True), Decimal('0.3'))
        self.assertIsNone(to_decimal('A DEFINIR', True))

    def test_amounts_match_raw_and_no_fx(self):
        from trace import raw_index, to_decimal
        for d in DATES:
            book, idx = pipeline.build(LAB, d, 'v2'), raw_index(LAB, d)
            for rid, r in book['receipts'].items():
                raw = to_decimal(idx[rid][2], r['source'] == 'aurora')
                if raw is not None:
                    self.assertEqual(Decimal(str(r['amount'])), raw, rid)
                self.assertIn(r['currency'], ('BRL', 'USD'))

    def test_trace_never_mixes_currencies(self):
        import trace as tr
        lines = []
        result = tr.trace(LAB, DATES[1], 'v2', 'João Pedro da Costa Lima', out=lines.append)
        self.assertEqual(len(result), 2)  # 13.3 rule 2: one customer per broker (was 4 before the addendum)
        self.assertTrue(any('inferred_tax_id=CL780624F' in line for line in lines))
        for c in result:
            self.assertEqual(len(c['brokers']), 1)
            for value in c['per_currency'].values():
                self.assertIsInstance(Decimal(value), Decimal)


class Replay(unittest.TestCase):
    def test_T12_replay_idempotent_and_check_green(self):
        with tempfile.TemporaryDirectory(dir=TMP) as t:
            hashes = []
            for i in (1, 2):
                out = Path(t) / f'run{i}'
                subprocess.run([sys.executable, '-I', '-X', 'utf8', str(REPO / 'poc/replay/replay_identity.py'),
                                '--out', str(out), '--state', str(Path(t) / f'state{i}')],
                               check=True, capture_output=True)
                hashes.append({p.relative_to(out).as_posix(): sha256(p.read_bytes()).hexdigest()
                               for p in sorted(out.rglob('*')) if p.is_file()})
            self.assertEqual(hashes[0], hashes[1])
            check = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(REPO / 'poc/checks/check_identity.py'),
                                    str(Path(t) / 'run1/identity/summary.json'),
                                    str(REPO / 'poc/checks/expected_identity.json')], capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout)

    def test_stamp_in_every_output(self):
        for v in ('v1', 'v2'):
            report = json.loads((REPO / f'evidence/replay_{v}.json').read_text(encoding='utf-8'))
            self.assertTrue(report['rule_version'].startswith(f'customer.key@{v}#'))
            for m in report['after'].values():
                self.assertTrue(m['stamps_agree'])


if __name__ == '__main__':
    unittest.main()
