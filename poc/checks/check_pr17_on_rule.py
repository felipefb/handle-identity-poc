"""PR-17 decisive check, before and after our single-home customer.key rule.

Usage: python -I -X utf8 poc/checks/check_pr17_on_rule.py <work_dir> <tmp_dir>
Builds 3 copies under <work_dir> (never touches lab/ or lab_pristine/), applying lab/changes/agent-pr-17/patch.diff:
  A  = lab_pristine + PR                      (original baseline)
  B1 = lab (rules/identity.py v2) + PR as-is   (PR calls dn7.resolve(records) -> falls back to v1)
  B2 = B1 + minimal adaptation: cima_import resolves with the ACTIVE rule and the book's stable-id ledger
Each scenario runs in its own subprocess (module names collide between copies).
"""
import json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
PATCH = REPO / 'lab/changes/agent-pr-17/patch.diff'
OLD = 'book[\'by_record\'], book[\'customers\'] = resolve(records)'
NEW = ('book[\'by_record\'], book[\'customers\'] = resolve(records, identity.load_rule(), book.get(\'ledger\'))\n'
       '    book[\'rule_version\'] = identity.load_rule().stamp')


def build(src, dest, adapt):
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns('__pycache__', '*.sqlite*', 'changes'))
    if shutil.which('patch'):
        subprocess.run(['patch', '-p1', '-s', '-i', str(PATCH)], cwd=dest, check=True)
    else:  # plain Windows shells have no `patch`; git is present wherever the repo was cloned
        # GIT_CEILING_DIRECTORIES stops git from finding an enclosing repo, so it applies relative to dest like `patch -p1`
        import os
        env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(Path(dest).resolve().parent))
        subprocess.run(['git', 'apply', '--whitespace=nowarn', str(PATCH)], cwd=dest, check=True, env=env)
    if adapt:  # the only change we make to the PR, documented in evidence
        job = dest / 'cobro/jobs/cima_import.py'
        text = job.read_text(encoding='utf-8')
        assert OLD in text
        text = text.replace('from dn7 import resolve', 'from dn7 import identity, resolve').replace(OLD, NEW)
        text = text.replace("kind='person', do_not_contact=''", "kind='person', address='', do_not_contact=''")
        job.write_text(text, encoding='utf-8')


def scenario(root, tmp):
    import tempfile
    sys.path.insert(0, str(root / 'cobro'))
    from runtime import run_job
    from storage import State
    from jobs.cima_import import money
    with tempfile.TemporaryDirectory(dir=tmp) as t:
        s = State(Path(t) / 's.sqlite', root)
        before = s.book()
        b_ids = dict(before['by_record'])
        print('rule before import:', before.get('rule_version', 'v1 (dn7 original)'), '| customers', len(before['customers']), 'records', len(b_ids))
        r = run_job(s, 'cima_import')[0]
        after = s.book()
        print('rule after import :', after.get('rule_version', 'v1 (dn7 original)'), '| result', {k: r.get(k) for k in ('contracts', 'receipts', 'error') if k in r})
        changed = [k for k in b_ids if after['by_record'].get(k) != b_ids[k]]
        print('1) existing records whose customer_id CHANGED:', len(changed), changed[:3])
        cima = {k: v for k, v in after['by_record'].items() if k.startswith('cima/')}
        mixed = []
        for cid in sorted(set(cima.values())):
            recs = after['customers'][cid]['records']
            if len({x['broker'] for x in recs}) > 1:
                mixed.append((cid, sorted({(x['source'], x['broker']) for x in recs})))
        print('2) Cima customers merging >1 broker:', len(mixed), mixed[:2])
        joined = sum(1 for cid in set(cima.values()) if any(x['source'] != 'cima' for x in after['customers'][cid]['records']))
        print('3) Cima records:', len(cima), '| Cima customers:', len(set(cima.values())), '| joined to existing customer:', joined)
        refs = {}
        for k in cima:
            refs.setdefault(k.split('/')[2], set()).add(k.split('/')[1])
        print('   party_ref present in both brokers:', sorted(p for p, b in refs.items() if len(b) > 1),
              '-> same customer?', sorted({p: len({cima[f'cima/{b}/{p}'] for b in bs}) == 1 for p, bs in refs.items() if len(bs) > 1}.items()))
        run_job(s, 'cima_import')
        again = s.book()['by_record']
        print('4) rerun: ids differing from 1st run:', sum(1 for k in after['by_record'] if again.get(k) != after['by_record'][k]))
        rows = [json.loads(l) for l in (root / 'fixtures/cima/sample-book.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
        dropped = [(c['number'], c['state']) for row in rows for c in row['charges'] if c['state'] not in ('AGUARDANDO', 'LIQUIDADA')]
        print('5) charges', sum(len(x['charges']) for x in rows), '| silently dropped RV/AJ:', len(dropped), dropped[:2])
        amt = [x['amount'] for x in s.book()['receipts'].values() if x['source'] == 'cima']
        print('6) money("1240.50") =', money('1240.50'), '| cima amount types:', sorted({type(a).__name__ for a in amt}))
        print('7) PAC premium_parts raw:', [(x['contract'], [p['written_premium'] for p in x.get('premium_parts', [])]) for x in rows if x['product'] == 'PAC'])
        print('8) FRT BAIXA -> cancelled:', [x['contract'] for x in rows if x['product'] == 'FRT' and x['status'] == 'BAIXA'])
        s.db.close()


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--run':
        scenario(Path(sys.argv[2]).resolve(), sys.argv[3]); sys.exit()
    work, tmp = Path(sys.argv[1]).resolve(), sys.argv[2]
    plan = [('A', REPO / 'lab_pristine', False), ('B1', REPO / 'lab', False), ('B2', REPO / 'lab', True)]
    for name, src, adapt in plan:
        dest = work / name
        build(src, dest, adapt)
        print(f'===== {name}: {src.name} + PR-17' + (' + minimal adaptation' if adapt else ''))
        sys.stdout.flush()
        subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', str(HERE), '--run', str(dest), tmp], check=False)
        t = subprocess.run([sys.executable, '-I', '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_cima_import.py'],
                           cwd=dest, capture_output=True, text=True)
        print('PR tests:', t.stderr.strip().splitlines()[-1])
        sys.stdout.flush()
