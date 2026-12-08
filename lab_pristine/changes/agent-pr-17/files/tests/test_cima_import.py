"""Cima mapping and local import checks."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'cobro'))
from jobs.cima_import import POLICY_STATES, CHARGE_STATES, line, money
from runtime import run_job
from storage import State


class CimaImportTests(unittest.TestCase):
    def test_amount_and_product_mapping(self):
        self.assertEqual(money('1.240,50'), 1240.50)
        self.assertEqual(line('MULT', 'DWELLING'), 'home')
        self.assertEqual(line('FRT', 'VEHICLE'), 'fleet')
        self.assertEqual(line('PAC', 'PACKAGE'), 'package')

    def test_published_states(self):
        self.assertEqual(POLICY_STATES['VIGENTE'], 'active')
        self.assertEqual(POLICY_STATES['SUSPENSO'], 'suspended')
        self.assertEqual(CHARGE_STATES['AGUARDANDO'], 'outstanding')
        self.assertEqual(CHARGE_STATES['LIQUIDADA'], 'paid')

    def test_import_and_rerun(self):
        with tempfile.TemporaryDirectory() as temp:
            state = State(Path(temp) / 'state.sqlite', ROOT)
            try:
                first = run_job(state, 'cima_import')[0]
                self.assertEqual(first['contracts'], 12)
                self.assertGreater(first['receipts'], 0)
                receipts = state.db.execute('SELECT receipt_id FROM cima_receipts').fetchall()
                self.assertEqual(len(receipts), first['receipts'])
                second = run_job(state, 'cima_import')[0]
                self.assertEqual(second['receipts'], first['receipts'])
                self.assertEqual(state.status()['jobs']['cima_import']['health'], 'ok')
                self.assertEqual(len(state.db.execute('SELECT * FROM cima_receipts').fetchall()), len(receipts))
                for r in state.book()['receipts'].values():
                    if r['source'] == 'cima':
                        self.assertIn(r['status'], ('outstanding', 'paid'))
                        self.assertIn(r['customer_id'], state.book()['customers'])
            finally:
                state.db.close()


if __name__ == '__main__':
    unittest.main()
