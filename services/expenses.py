"""Object-oriented expense calculations for FleetTrack."""

from abc import ABC, abstractmethod
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from services.exceptions import InvalidExpenseError


class Expense(ABC):
    """Abstract base class for fleet expenses."""

    def __init__(self, vehicle_id, description):
        if type(vehicle_id) is not int or vehicle_id <= 0:
            raise InvalidExpenseError(
                "Vehicle ID must be a positive integer."
            )

        self._vehicle_id = vehicle_id
        self.__description = description

    @property
    def vehicle_id(self):
        return self._vehicle_id

    @property
    def description(self):
        return self.__description

    @staticmethod
    def _validate_amount(value, field, allow_zero=False):
        try:
            amount = Decimal(str(value))
        except (InvalidOperation, ValueError, TypeError):
            raise InvalidExpenseError(
                f"{field} must be a valid number."
            ) from None

        if not amount.is_finite():
            raise InvalidExpenseError(
                f"{field} must be a finite number."
            )

        if amount < 0 or (amount == 0 and not allow_zero):
            raise InvalidExpenseError(
                f"{field} contains an invalid amount."
            )

        return amount

    @staticmethod
    def _round_money(amount):
        return amount.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

    @abstractmethod
    def calculate_cost(self):
        """Calculate the expense amount."""
        pass

    def to_dict(self):
        return {
            "vehicle_id": self.vehicle_id,
            "description": self.description,
            "expense_type": self.__class__.__name__,
            "total_cost": float(self.calculate_cost())
        }


class FuelExpense(Expense):
    """Represents a vehicle fuel expense."""

    def __init__(self, vehicle_id, liters, price_per_liter):
        super().__init__(vehicle_id, "Fuel Expense")

        self.__liters = self._validate_amount(
            liters, "Fuel liters"
        )

        self.__price_per_liter = self._validate_amount(
            price_per_liter, "Price per liter"
        )

    @property
    def liters(self):
        return self.__liters

    @property
    def price_per_liter(self):
        return self.__price_per_liter

    def calculate_cost(self):
        return self._round_money(
            self.__liters * self.__price_per_liter
        )


class MaintenanceExpense(Expense):
    """Represents a vehicle maintenance expense."""

    def __init__(
        self,
        vehicle_id,
        actual_cost,
        description="Maintenance Expense"
    ):
        super().__init__(vehicle_id, description)

        self.__actual_cost = self._validate_amount(
            actual_cost,
            "Maintenance cost",
            allow_zero=True
        )

    @property
    def actual_cost(self):
        return self.__actual_cost

    def calculate_cost(self):
        return self._round_money(self.__actual_cost)


def calculate_total_expenses(expenses):
    """Calculate combined expenses using polymorphism."""

    total = Decimal("0.00")

    for expense in expenses:
        if not isinstance(expense, Expense):
            raise InvalidExpenseError(
                "All items must be Expense objects."
            )

        total += expense.calculate_cost()

    return total

def calculate_recursive_total(expenses):
    """Calculate total fleet expenses using recursion."""

    def sum_range(start, end):
        # Base case: no expenses.
        if start >= end:
            return Decimal("0.00")

        # Base case: one expense.
        if end - start == 1:
            expense = expenses[start]

            if not isinstance(expense, Expense):
                raise InvalidExpenseError(
                    "All items must be Expense objects."
                )

            return expense.calculate_cost()

        # Recursive case: divide expenses into two groups.
        middle = (start + end) // 2

        return (
            sum_range(start, middle)
            + sum_range(middle, end)
        )

    return sum_range(0, len(expenses))
