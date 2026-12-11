> This document refers to the retained dashboard/maintenance comparison at `/compare/legacy`. The new main fuel-logging comparison at `/compare` is documented in `fuel-comparison.md`.

# AI Slop vs. Engineered

This is a retrospective comparison baseline, not an original historical version. Confirm with the instructor whether this satisfies the first-version requirement. Preserve the baseline and prompt unchanged. Never deploy its executable code publicly.

## Capture evidence
Use browser developer tools responsive mode at 1440 x 900 and 390 x 844 for both dashboard versions. Open ai-slop/dashboard.html locally for before; use the actual FleetTrack owner dashboard for after. Capture the maintenance form in both versions at 1440 x 900. Save PNG files under static/images/comparison using dashboard-before-desktop.png, dashboard-after-desktop.png, dashboard-before-mobile.png, dashboard-after-mobile.png, maintenance-before.png and maintenance-after.png. Use hypothetical data only.

## Tests
From the project root, run `py -m unittest discover -s ai-slop -p test_contract.py -v` for baseline. Run `py -m unittest discover -s tests -p test_comparison_contract.py -v` for engineered. Both use the same four maintenance input cases. Record actual output and screenshots. No results are claimed here.

## Comparison
Use the ten rows on /compare/legacy as a draft; verify each against the source and actual browser behavior, then copy the verified table and screenshots into README section 15 and slides. Add actual test results to the Compare page. Keep the baseline outside static and do not register its routes in FleetTrack.
