# User Management and Maintenance table updates

## User Management
- Server-side pagination: 10 users per page, with numbered navigation, Previous/Next, and the filtered result range.
- Search by full name or email using case-insensitive substring matching. Use the Search button or Enter to apply the search.
- Role dropdown: All Roles, Fleet Owner, Driver, and Mechanic. Changing the role submits the filter automatically; the Search button also works without JavaScript.
- Search and role filters combine and run against all users before pagination. Pagination links retain both filters; submitting a new search or role starts at page 1. Reset clears both filters.
- Removed the previous ascending/descending Role header controls and restored the original owner-first ordering, with names and user IDs breaking ties consistently.
- The panel's overall user statistics remain unfiltered; the pagination range reflects only matching records. No-match results show an explicit empty state.

## Maintenance Schedules
- Click the Status header to toggle ascending (`status_sort=asc`: Due / Overdue first) and descending (`status_sort=desc`: Upcoming first).
- Existing date and mileage due calculations are unchanged. A vehicle is overdue if at least one active service is due or overdue.
- Sorting applies to the entire filtered vehicle list before its existing 10-vehicle pagination, and to individual services within each expanded vehicle.
- Search, vehicle type, mechanic vehicle-status filter, and pagination retain the selected sort. Sorting inside expanded vehicle details keeps that vehicle open, on the relevant page.
- Fixed missing vehicle identifiers for owner maintenance groups so expansion and focus work independently for each vehicle.

## Verification
- 38 automated tests passed (30 original tests plus 8 table regression tests).
- The database, pipeline source/output files, and maintenance route/template are byte-identical to the preceding release.
- Server-side rendering, filters, pagination, and access permissions were tested using Flask's test client. JavaScript syntax validation passed. No interactive browser visual check was performed.
