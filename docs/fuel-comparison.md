> Historical comparison documentation supplied by FleetTrack(3). Its original test counts describe that source version. The current merged test results are in `test-results.txt`. The current main `/compare` page now displays the donor desktop and mobile comparison evidence. See `sidebar-comparison-update.md` for the updated navigation and regression results.

# AI Slop vs. Engineered Implementation

## 1. Project Information

- **Project:** FleetTrack — Vehicle Fuel and Maintenance Management System
- **Selected Feature:** Fuel Logging
- **AI Tool:** ChatGPT
- **Evaluation Date:** December 11, 2026
- **Language:** Python
- **Framework:** Flask
- **Database:** SQLite

## 2. Objective

This comparison demonstrates the difference between an initial, unreviewed AI-generated prototype and a more structured, validated, and tested software implementation.

The objective is not to discourage the use of artificial intelligence but to demonstrate the importance of human review, software engineering practices, security, testing, and usability.

## 3. Original AI Prompt

> Create a simple vehicle fuel logging feature using Python Flask and HTML. Allow users to enter the vehicle name, transaction date, odometer reading, fuel liters, and price per liter. Automatically calculate the total fuel expense and display the records in a table. Include a simple responsive interface.

## 4. AI Slop Implementation

The initial AI-generated implementation is preserved in `ai-slop/fuel_log.py`.

It provides basic fuel entry, expense calculation, and transaction listing. However, it lacks several safeguards required by a reliable fleet management system.

The prototype is isolated from the main application and uses temporary in-memory storage.

## 5. Engineered Implementation

The engineered version uses the existing FleetTrack application and integrates:

- Flask routes and separate model modules.
- SQLite database persistence.
- Authentication and role-based authorization.
- Vehicle assignment restrictions.
- Server-side input validation.
- Odometer consistency validation.
- Parameterized SQL queries.
- Transaction management.
- Fuel creation audit logging.
- Responsive interfaces.
- Automated regression testing.

## 6. Desktop Comparison

### AI Slop

![AI Slop Desktop](screenshots/ai-slop/desktop.png)

### Engineered

![Engineered Desktop](screenshots/engineered/desktop.png)

### Engineered Fuel Entry Form

![Engineered Form Desktop](screenshots/engineered/form-desktop.png)

## 7. Mobile Comparison

### AI Slop

![AI Slop Mobile](screenshots/ai-slop/mobile.png)

### Engineered

![Engineered Mobile](screenshots/engineered/mobile.png)

### Engineered Fuel Entry Form

![Engineered Form Mobile](screenshots/engineered/form-mobile.png)

The requested desktop viewport is 1440 × 900 pixels, while the requested mobile viewport is 390 × 844 pixels.

## 8. Ten-Criteria Comparison

| Criterion | AI Slop | Engineered |
|---|---|---|
| Code quality | Single-file implementation | Separate routes, models, templates, and services |
| Input validation | Basic numeric conversion | Server-side validation and business rules |
| Security | No authentication | Authentication, role restrictions, and CSRF protection |
| Error handling | Unhandled invalid numeric input | User-friendly validation messages |
| Calculation accuracy | Basic floating-point multiplication | Server-side calculation rounded to two decimal places |
| Database integrity | Temporary in-memory records | SQLite persistence, constraints, and transaction protection |
| User interface | Basic form and table | Integrated navigation, organized forms, and statistics |
| Responsiveness | Mobile table overflow | Responsive cards and form layout |
| Accessibility | Placeholder-based inputs | Persistent labels, instructions, and required indicators |
| Testing | No original automated tests | Automated comparison and regression tests |

## 9. Automated Comparison Results

| Test Scenario | AI Slop | Engineered |
|---|---|---|
| Valid transaction and calculation | Pass | Pass |
| Negative fuel quantity | Fail | Pass |
| Zero fuel quantity | Fail | Pass |
| Negative fuel price | Fail | Pass |
| Zero fuel price | Fail | Pass |
| Invalid numeric input | Fail | Pass |
| Invalid transaction date | Fail | Pass |
| Empty vehicle | Fail | Pass |
| Negative odometer | Fail | Pass |
| Equal current odometer | Fail | Pass |
| Non-finite fuel quantity | Fail | Pass |
| Unauthenticated submission | Fail | Pass |
| Data persistence | Fail | Pass |
| **Expected behaviors satisfied** | **1/13** | **13/13** |

The comparison tests confirm both successful behavior and observed weaknesses. A passing comparison test may therefore confirm that the baseline fails an expected application requirement.

## 10. Quantitative Results

| Metric | Result |
|---|---:|
| AI Slop expected behavior compliance | 7.69% |
| Engineered expected behavior compliance | 100% |
| Difference | 92.31 percentage points |
| Comparison tests executed | 13 |
| Comparison tests passed | 13 |
| Comparison execution time | 1.848 seconds |
| Full regression tests executed | 139 |
| Full regression tests passed | 139 |
| Full regression execution time | 11.224 seconds |

These percentages apply only to the selected comparison scenarios and do not represent overall software quality or code coverage.

## 11. Reproducing the Tests

Run the comparison suite:

```bash
python -m unittest tests.test_fuel_comparison -v
```

Run the complete regression suite:

```bash
python -m unittest discover -s tests -v
```

Testing evidence:

- [Comparison Test Results](comparison-test-results.txt)
- [Full Regression Test Results](test-results.txt)

The tests use isolated temporary databases to protect existing FleetTrack records.

## 12. Observed Improvements

The engineered implementation provides stronger data validation, access control, persistent storage, transaction protection, and user guidance.

The AI-generated prototype successfully performs basic fuel expense calculations, demonstrating that AI can produce a functional starting point. However, additional engineering is necessary to satisfy the application's operational requirements.

## 13. Limitations

- The prototype was generated specifically for this comparison and is not a historical FleetTrack release.
- The screenshots contain different demonstration datasets.
- Accessibility observations are based on visual inspection rather than formal accessibility certification.
- Persistence was verified using a separate SQLite connection rather than a complete application restart.
- The engineered fuel module still uses floating-point arithmetic.
- Future transaction date validation and additional audit logging remain possible improvements.
- The comparison does not constitute a comprehensive security or performance audit.

## 14. Conclusion

Artificial intelligence can accelerate software development, but generated code must be reviewed, validated, tested, and integrated responsibly.

FleetTrack demonstrates how software engineering practices can improve an initial AI-generated concept through structured implementation, database persistence, security controls, business rules, responsive design, and automated testing.

The results highlight the importance of human oversight when developing reliable software systems.