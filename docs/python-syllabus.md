# Python syllabus mapping

| Topic | Working code location |
|---|---|
| Variables, numeric/string/bool types, comments | models/reports.py, get_fuel_performance; config.py |
| Input and output, string methods | scripts/create_owner.py, create_owner; routes/auth.py |
| Addition, subtraction, division | models/reports.py, get_fuel_performance |
| Multiplication | models/reports.py, get_monthly_expenses (list repetition); fuel transaction calculations in models/fuel.py |
| Floor division | models/expenses.py, total_expenses; routes/maintenance.py, maintenance_list |
| Modulo | scripts/seed.py, seed_database |
| Exponentiation (`**`) | `models/reports.py` — `Report.get_fuel_performance()` | Calculates fuel efficiency variance using `** 2` and population standard deviation using `** 0.5`. Verified by five automated tests in `tests/test_efficiency_variation.py`. |
| if/elif/else | routes/users.py; routes/auth.py |
| for, continue | scripts/seed.py, seed_database |
| while, break | services/holidays.py, check (bounded next-business-day search) |
| Lists, tuples, dictionaries | models/reports.py, get_summary and get_monthly_expense_breakdown |
| Sets | routes/maintenance.py, maintenance_list |
| Functions and modules | services/holidays.py, holidays and check |
| File input/output | database/db.py, init_db (reads SQL schema); routes/reports.py, encode_chart (in-memory PNG) |
| Exceptions and custom exceptions | models/expenses.py, ExpenseError; services/holidays.py, HolidayError |
| try/except/else | models/expenses.py, FleetExpense.__init__ |
| finally | routes/reports.py, encode_chart (cleanup on success or failure) |
| Classes, objects, constructors, instance attributes | models/expenses.py, FleetExpense and subclasses; models/reports.py, get_summary |
| Protected and private attributes | models/expenses.py, FleetExpense._amount and __amount |
| Inheritance, overriding, polymorphism | models/expenses.py, FuelExpense, MaintenanceExpense, total_expenses |
| Recursion | models/expenses.py, total_expenses (balanced aggregation; logarithmic call depth) |
| Git/GitHub | Requires actual repository history and review evidence |

Expense objects preserve recorded monetary totals rather than recalculating historical transactions. Both categories currently return their stored cost; the common interface permits category-specific calculation later. The report uses the objects for combined totals and monthly breakdowns. The pipeline adds three execution-related tables and shares these expense classes with the existing report. See `docs/pipeline.md`.

Pipeline examples: sets (`pipeline/acquire.py`), custom exceptions (`services/exceptions.py`), file I/O and atomic replacement (`pipeline/store.py`, `pipeline/run.py`), Decimal arithmetic and recursion (`models/expenses.py`, `pipeline/process.py`), encapsulation (`pipeline/monitor.py`) and persistence (`pipeline/repository.py`).
