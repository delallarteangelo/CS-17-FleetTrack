
import unittest

from decimal import Decimal

from services.exceptions import (
    FleetTrackError,
    DataValidationError,
    InvalidExpenseError,
    PipelineError,
    ExternalAPIError,
    FileProcessingError
)

from services.expenses import (
    Expense,
    FuelExpense,
    MaintenanceExpense,
    calculate_total_expenses,
    calculate_recursive_total
)


class TestCustomExceptions(unittest.TestCase):

    def test_validation_exception_inheritance(self):
        self.assertTrue(
            issubclass(DataValidationError, FleetTrackError)
        )

    def test_expense_exception_inheritance(self):
        self.assertTrue(
            issubclass(InvalidExpenseError, DataValidationError)
        )

    def test_external_exception_inheritance(self):
        self.assertTrue(
            issubclass(ExternalAPIError, FleetTrackError)
        )

    def test_file_exception_inheritance(self):
        self.assertTrue(
            issubclass(FileProcessingError, FleetTrackError)
        )

    def test_pipeline_exception_message(self):
        error = PipelineError("Validate", "Invalid record")

        self.assertIn("Validate", str(error))
        self.assertIn("Invalid record", str(error))

    def test_custom_exception_can_be_caught(self):
        with self.assertRaises(FleetTrackError):
            raise InvalidExpenseError("Invalid expense")


class TestExpenseOOP(unittest.TestCase):

    def test_abstract_class_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            Expense(1, "Test")

    def test_fuel_inheritance(self):
        expense = FuelExpense(1, 10, 60)
        self.assertIsInstance(expense, Expense)

    def test_maintenance_inheritance(self):
        expense = MaintenanceExpense(1, 1500)
        self.assertIsInstance(expense, Expense)

    def test_fuel_cost(self):
        expense = FuelExpense(1, 20, 65)

        self.assertEqual(
            expense.calculate_cost(),
            Decimal("1300.00")
        )

    def test_maintenance_cost(self):
        expense = MaintenanceExpense(1, 2500)

        self.assertEqual(
            expense.calculate_cost(),
            Decimal("2500.00")
        )

    def test_polymorphism(self):
        expenses = [
            FuelExpense(1, 10, 60),
            MaintenanceExpense(1, 1500)
        ]

        costs = [
            expense.calculate_cost()
            for expense in expenses
        ]

        self.assertEqual(
            costs,
            [
                Decimal("600.00"),
                Decimal("1500.00")
            ]
        )

    def test_vehicle_id_property(self):
        expense = FuelExpense(5, 10, 60)

        self.assertEqual(expense.vehicle_id, 5)

    def test_private_description(self):
        expense = MaintenanceExpense(1, 100)

        self.assertFalse(
            hasattr(expense, "__description")
        )

    def test_expense_serialization(self):
        expense = FuelExpense(1, 10, 60)

        result = expense.to_dict()

        self.assertEqual(result["vehicle_id"], 1)
        self.assertEqual(result["total_cost"], 600.0)
        self.assertEqual(result["expense_type"], "FuelExpense")


class TestExpenseValidation(unittest.TestCase):

    def test_negative_fuel_liters(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(1, -1, 60)

    def test_zero_fuel_liters(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(1, 0, 60)

    def test_negative_fuel_price(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(1, 10, -60)

    def test_zero_fuel_price(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(1, 10, 0)

    def test_negative_maintenance_cost(self):
        with self.assertRaises(InvalidExpenseError):
            MaintenanceExpense(1, -100)

    def test_zero_maintenance_cost_boundary(self):
        expense = MaintenanceExpense(1, 0)

        self.assertEqual(
            expense.calculate_cost(),
            Decimal("0.00")
        )

    def test_invalid_vehicle_id(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(0, 10, 60)

    def test_boolean_vehicle_id(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(True, 10, 60)

    def test_non_numeric_amount(self):
        with self.assertRaises(InvalidExpenseError):
            FuelExpense(1, "invalid", 60)

    def test_nan_amount(self):
        with self.assertRaises(InvalidExpenseError):
            MaintenanceExpense(1, float("nan"))

    def test_infinite_amount(self):
        with self.assertRaises(InvalidExpenseError):
            MaintenanceExpense(1, float("inf"))

    def test_money_rounding(self):
        expense = MaintenanceExpense(1, "100.005")

        self.assertEqual(
            expense.calculate_cost(),
            Decimal("100.01")
        )


class TestExpenseRecursion(unittest.TestCase):

    def test_empty_iterative_total(self):
        self.assertEqual(
            calculate_total_expenses([]),
            Decimal("0.00")
        )

    def test_empty_recursive_total(self):
        self.assertEqual(
            calculate_recursive_total([]),
            Decimal("0.00")
        )

    def test_single_recursive_expense(self):
        expenses = [
            MaintenanceExpense(1, 500)
        ]

        self.assertEqual(
            calculate_recursive_total(expenses),
            Decimal("500.00")
        )

    def test_multiple_recursive_expenses(self):
        expenses = [
            FuelExpense(1, 10, 60),
            MaintenanceExpense(1, 1500),
            FuelExpense(2, 20, 50)
        ]

        self.assertEqual(
            calculate_recursive_total(expenses),
            Decimal("3100.00")
        )

    def test_recursive_and_iterative_totals_match(self):
        expenses = [
            FuelExpense(1, 10, 60),
            MaintenanceExpense(2, 2000),
            FuelExpense(3, 15, 65)
        ]

        self.assertEqual(
            calculate_recursive_total(expenses),
            calculate_total_expenses(expenses)
        )

    def test_large_recursive_collection(self):
        expenses = [
            MaintenanceExpense(1, 1)
            for _ in range(1000)
        ]

        self.assertEqual(
            calculate_recursive_total(expenses),
            Decimal("1000.00")
        )

    def test_invalid_iterative_expense(self):
        with self.assertRaises(InvalidExpenseError):
            calculate_total_expenses(["invalid"])

    def test_invalid_recursive_expense(self):
        with self.assertRaises(InvalidExpenseError):
            calculate_recursive_total(["invalid"])


if __name__ == "__main__":
    unittest.main()
