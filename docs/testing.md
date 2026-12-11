# FleetTrack — Automated Testing

## 1. Testing Overview

FleetTrack uses Python's built-in `unittest` framework to verify database operations, object-oriented programming, data processing, REST API functionality, authorization, and external API integration.

## 2. Running the Tests

From the project root directory, execute:

```bash
python -m unittest discover -s tests -v
```

## 3. Test Results

Verification date: December 10, 2026

| Test Module | Tests | Passed | Failed |
|---|---:|---:|---:|
| test_database.py | 10 | 10 | 0 |
| test_expenses.py | 35 | 35 | 0 |
| test_pipeline.py | 28 | 28 | 0 |
| test_api.py | 25 | 25 | 0 |
| test_holiday_api.py | 28 | 28 | 0 |
| **Total** | **126** | **126** | **0** |

- Passing rate: 100%
- Execution time: 6.956 seconds
- Final result: OK

## 4. Testing Strategies

### Positive Testing

Verifies successful operations using valid inputs, including expense calculations, database transactions, pipeline execution, REST API requests, and holiday retrieval.

### Negative Testing

Verifies proper handling of invalid inputs, unauthorized access, corrupted data, unavailable resources, network failures, and invalid expense values.

### Boundary Testing

Verifies empty datasets, zero maintenance costs, pagination limits, supported year boundaries, exact cache expiration, and retry cooldown expiration.

## 5. Database Isolation

Automated tests use temporary SQLite databases rather than the application's existing database.

Each database test receives an isolated environment that is removed after execution.

## 6. External API Mocking

External HTTP responses are simulated using `unittest.mock`. This allows successful requests, timeouts, connection failures, invalid responses, cache expiration, and recovery mechanisms to be tested without relying on internet connectivity.

## 7. Pipeline Testing

All six processing stages are covered:

- Acquire
- Validate
- Clean
- Process
- Store
- Serve

Additional tests verify execution monitoring, persistent storage, failed executions, and recovery.

## 8. Security Testing

REST API tests verify authentication, role-based authorization, inactive accounts, stale sessions, input validation, and controlled error responses.

## 9. Regression Testing

The complete test suite was executed before and after removing unreachable code from the holiday advisory service. All 126 tests passed during both executions.

## 10. Testing Limitations

Passing tests demonstrate that the tested scenarios behave as expected. They do not guarantee the absence of all software defects.

Browser compatibility, accessibility, deployment behavior, and complete end-to-end workflows require additional manual verification.

## 11. Test Evidence

The automated test execution log is available in [test-results.txt](test-results.txt).

## 12. Conclusion

FleetTrack successfully passed all 126 automated tests, demonstrating reliable behavior across the covered functional, validation, security, and recovery scenarios.