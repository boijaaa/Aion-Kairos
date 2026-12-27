"""Regression checks for the two derived tables. Only in-memory copies are edited."""
if not __debug__:
    raise SystemExit('Checks require assertions. Disable -O and PYTHONOPTIMIZE.')

from decimal import Decimal
import unittest

import check


class ReopeningTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = check.table('pairs')
        cls.course = check.table('course')
        cls.counts = check.table('reopening_counts')
        cls.totals = check.reopening_totals(cls.counts, cls.pairs, cls.course)
        cls.times = check.table('times')
        cls.reopening = check.table('reopening')

    def test_saved_tables(self):
        check.check_reopening(self.totals, self.times, self.reopening)

    def test_single_cell_changes(self):
        for name in ('times', 'reopening'):
            rows = getattr(self, name)
            for i, row in enumerate(rows):
                for key, value in row.items():
                    with self.subTest(table=name, row=i, field=key):
                        changed = rows.copy()
                        replacement = 'X' if key in ('condition', 'hand', 'half') else str(Decimal(value) + Decimal('0.0001'))
                        changed[i] = {**row, key: replacement}
                        args = (changed, self.reopening) if name == 'times' else (self.times, changed)
                        with self.assertRaises(AssertionError):
                            check.check_reopening(self.totals, *args)

    def test_inconsistent_counts(self):
        for key in ('pair', 'errors', 'never', 'reopened_7', 'partner_wrong_13'):
            with self.subTest(field=key):
                changed = self.counts.copy()
                changed[0] = {**changed[0], key: str(int(changed[0][key]) + 1)}
                with self.assertRaises(AssertionError):
                    check.reopening_totals(changed, self.pairs, self.course)


if __name__ == '__main__':
    unittest.main()
