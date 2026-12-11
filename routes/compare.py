from flask import Blueprint, render_template
from routes.auth import login_required

compare_bp = Blueprint("compare", __name__)


@compare_bp.route("/compare/fuel")
@compare_bp.route("/compare")
@login_required
def compare_page():

    scenarios = [
        ("Valid transaction and calculation", True, True),
        ("Negative fuel quantity", False, True),
        ("Zero fuel quantity", False, True),
        ("Negative fuel price", False, True),
        ("Zero fuel price", False, True),
        ("Invalid numeric input", False, True),
        ("Invalid transaction date", False, True),
        ("Empty vehicle", False, True),
        ("Negative odometer", False, True),
        ("Equal current odometer", False, True),
        ("Non-finite fuel quantity", False, True),
        ("Unauthenticated submission", False, True),
        ("Data persistence", False, True),
    ]

    criteria = [
        ("Code quality",
         "Single-file implementation",
         "Separate routes, models and templates"),

        ("Input validation",
         "Basic numeric conversion",
         "Server-side validation and business rules"),

        ("Security",
         "No authentication",
         "Authentication, role restrictions and CSRF protection"),

        ("Error handling",
         "Unhandled conversion errors",
         "User-friendly validation messages"),

        ("Calculation accuracy",
         "Raw floating-point multiplication",
         "Server-side calculation rounded to two decimal places"),

        ("Database integrity",
         "Temporary in-memory storage",
         "SQLite persistence and transaction protection"),

        ("User interface",
         "Basic form and table",
         "Integrated navigation, forms and statistics"),

        ("Responsiveness",
         "Mobile table overflow",
         "Responsive forms and cards"),

        ("Accessibility",
         "Placeholder-based inputs",
         "Persistent labels and field instructions"),

        ("Testing",
         "No original automated tests",
         "Automated comparison and regression tests"),
    ]

    total = len(scenarios)
    baseline_passed = sum(row[1] for row in scenarios)
    engineered_passed = sum(row[2] for row in scenarios)

    return render_template(
        "compare.html",
        scenarios=scenarios,
        criteria=criteria,
        total=total,
        baseline_passed=baseline_passed,
        engineered_passed=engineered_passed,
        baseline_percentage=round(
            baseline_passed / total * 100, 2
        ),
        engineered_percentage=round(
            engineered_passed / total * 100, 2
        ),

        regression_tests=188,
        active_page="compare"
    )
