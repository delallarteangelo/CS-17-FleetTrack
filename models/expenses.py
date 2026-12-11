"""Expense objects for the monthly fleet report."""
from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


class ExpenseError(ValueError):
    """Invalid expense amount."""


class FleetExpense(ABC):
    def __init__(self, amount):
        try:
            value = Decimal(str(amount))
        except (TypeError, ValueError, InvalidOperation) as exc:
            raise ExpenseError('Expense must be numeric') from exc
        else:
            if not value.is_finite() or value < 0:
                raise ExpenseError('Expense must be finite and nonnegative')
            self.__amount = value

    @property
    def _amount(self):
        return float(self.__amount)

    @abstractmethod
    def calculate_cost(self):
        """Return the recorded expense in pesos."""


class FuelExpense(FleetExpense):
    category = 'fuel'

    def calculate_cost(self):
        return self._amount


class MaintenanceExpense(FleetExpense):
    category = 'maintenance'

    def calculate_cost(self):
        return self._amount


def total_expenses_decimal(expenses):
    """Divide-and-conquer aggregation with logarithmic recursion depth."""
    def subtotal(start, end):
        if start == end:
            return Decimal("0.00")
        if end - start == 1:
            return Decimal(str(expenses[start].calculate_cost()))
        middle = (start + end) // 2
        return subtotal(start, middle) + subtotal(middle, end)
    return subtotal(0, len(expenses))


def total_expenses(expenses):
    return float(total_expenses_decimal(expenses).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def monthly_combined(fuel, maintenance):
    if len(fuel) != len(maintenance):
        raise ExpenseError('Monthly series must have equal lengths')
    return [total_expenses((FuelExpense(f), MaintenanceExpense(m)))
            for f, m in zip(fuel, maintenance)]
