"""PR-17 decisive check: identity impact of cima_import, run on a COPY of the lab with the PR applied.

Usage: python -I -X utf8 poc/checks/check_pr17.py <patched_copy> <tmp_dir> [--build-from lab_pristine lab/changes/agent-pr-17/files]
--build-from (re)creates <patched_copy> = lab_pristine + the PR's files (never touches lab/ or lab_pristine/).
"""
import shutil, sys, tempfile, json
from pathlib import Path
if '--build-from' in sys.argv:
    i = sys.argv.index('--build-from')
    pristine, files = Path(sys.argv[i + 1]), Path(sys.argv[i + 2])
    dest = Path(sys.argv[1])
    shutil.rmtree(dest, ignore_errors=True)
    shutil.copytree(pristine, dest, ignore=shutil.ignore_patterns('__pycache__', '*.sqlite*'))
    shutil.copytree(files, dest, dirs_exist_ok=True)
    del sys.argv[i:i + 3]
ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT / 'cobro'))
from runtime import run_job
from storage import State
from jobs.cima_import import money
with tempfile.TemporaryDirectory(dir=sys.argv[2]) as t:
    s = State(Path(t) / 's.sqlite', ROOT)
    before = s.book()
    before_ids = {k: v for k, v in before['by_record'].items()}
    print('before: customers', len(before['customers']), 'records', len(before_ids))
    r = run_job(s, 'cima_import')[0]; print('import result', r)
    after = s.book()
    changed = [k for k in before_ids if after['by_record'].get(k) != before_ids[k]]
    print('1) existing records whose customer_id CHANGED after Cima import:', len(changed), changed[:5])
    mixed = []
    for cid, c in after['customers'].items():
        brokers = {(x['source'], x['broker']) for x in c['records']}
        if len({b for _, b in brokers}) > 1 and any(src == 'cima' for src, _ in brokers):
            mixed.append((cid, sorted(brokers)))
    print('2) customers merging records from >1 broker (involving cima):', len(mixed))
    for m in mixed[:5]: print('   ', m)
    rows = [json.loads(l) for l in (ROOT/'fixtures/cima/sample-book.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    allc = [c for row in rows for c in row['charges']]
    dropped = [(row['account'], row['contract'], c['number'], c['state'], c['value']) for row in rows for c in row['charges'] if c['state'] not in ('AGUARDANDO','LIQUIDADA')]
    print('3) charges in export:', len(allc), 'imported receipts:', r['receipts'], 'silently dropped (RV/AJ):', dropped)
    print('4) money("1240.50") =', money('1240.50'), '; money("0,1")+money("0,2") =', money('0,1')+money('0,2'), '(float)')
    pac = [(row['contract'], [p['written_premium'] for p in row.get('premium_parts', [])]) for row in rows if row['product']=='PAC']
    print('5) PAC premium_parts stored raw (strings, not normalized):', pac)
    frt = [(row['contract'], row['status']) for row in rows if row['product']=='FRT' and row['status']=='BAIXA']
    print('6) FRT BAIXA mapped to cancelled (README: replaced schedule):', frt)
    s.db.close()
