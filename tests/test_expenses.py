import unittest
from models.expenses import (FleetExpense, FuelExpense, MaintenanceExpense,
                             ExpenseError, total_expenses, monthly_combined)


class ExpenseTests(unittest.TestCase):
    def test_inherited_constructor(self):
        for cls in (FuelExpense, MaintenanceExpense):
            expense = cls(12.5)
            self.assertIsInstance(expense, FleetExpense)
            self.assertEqual(expense.calculate_cost(), 12.5)

    def test_polymorphic_total(self):
        self.assertEqual(total_expenses([FuelExpense(10), MaintenanceExpense(20)]), 30)

    def test_empty_and_large(self):
        self.assertEqual(total_expenses([]), 0)
        self.assertEqual(total_expenses([FuelExpense(1)] * 4096), 4096)

    def test_invalid(self):
        for value in (-1, float('nan'), float('inf'), None, 'bad'):
            with self.subTest(value=value), self.assertRaises(ExpenseError):
                FuelExpense(value)

    def test_monthly(self):
        self.assertEqual(monthly_combined([1, 0], [2, 0]), [3, 0])
        with self.assertRaises(ExpenseError):
            monthly_combined([1], [])
