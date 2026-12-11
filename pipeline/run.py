"""Command-line runner for the FleetTrack data pipeline."""

import json
import os
import tempfile

from pathlib import Path
from flask import current_app

from pipeline.acquire import acquire_data
from pipeline.validate import validate_data
from pipeline.clean import clean_data
from pipeline.process import process_data
from pipeline.store import store_data, OUTPUT_DIR
from pipeline.serve import serve_data
from pipeline.monitor import PipelineMonitor
from pipeline.repository import PipelineRepository
from services.exceptions import PipelineError


REPORT_FILE = OUTPUT_DIR / "latest_execution.json"

HISTORY_DIR = OUTPUT_DIR / "history"


def write_execution_report(report, destination):
    """Write an execution report using atomic replacement."""

    destination = Path(destination)

    temporary_path = None

    try:

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=".execution_",
            suffix=".tmp",
            delete=False
        ) as file:

            temporary_path = Path(file.name)

            json.dump(
                report,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )

            file.flush()

            os.fsync(file.fileno())

        os.replace(
            temporary_path,
            destination
        )

    except (OSError, TypeError, ValueError) as error:

        raise PipelineError(
            "Monitor",
            f"Unable to save execution report: {error}"
        ) from error

    finally:

        if temporary_path is not None:

            try:
                temporary_path.unlink(missing_ok=True)

            except OSError:
                pass


def save_execution_report(report):
    """Save the latest report and its historical copy."""

    output_dir = Path(current_app.config.get("PIPELINE_OUTPUT_DIR", OUTPUT_DIR))
    history_file = (
        output_dir / "history" /
        f"{report['run_id']}.json"
    )

    write_execution_report(
        report,
        history_file
    )

    write_execution_report(
        report,
        output_dir / "latest_execution.json"
    )


def run_pipeline():
    """Execute all six pipeline stages with SQLite persistence.

    Requires an active Flask application context.
    """

    monitor = PipelineMonitor()

    analytics = None

    initial_report = monitor.get_report()

    # Register the execution before processing begins.

    PipelineRepository.create_run(
        monitor.run_id,
        initial_report["started_at"]
    )

    try:

        acquired = monitor.run_stage(
            "Acquire",
            acquire_data
        )

        validated = monitor.run_stage(
            "Validate",
            validate_data,
            acquired,
            input_count=acquired["record_count"]
        )

        cleaned = monitor.run_stage(
            "Clean",
            clean_data,
            validated,
            input_count=validated["record_count"]
        )

        processed = monitor.run_stage(
            "Process",
            process_data,
            cleaned,
            input_count=cleaned["record_count"]
        )

        stored = monitor.run_stage(
            "Store",
            store_data,
            processed,
            run_id=monitor.run_id,
            output_path=Path(current_app.config.get("PIPELINE_OUTPUT_DIR", OUTPUT_DIR)) / "latest_results.json",
            input_count=processed["record_count"]
        )

        analytics = monitor.run_stage(
            "Serve",
            serve_data,
            run_id=monitor.run_id,
            allow_running=True,
            input_count=stored["record_count"]
        )

    except Exception as error:

        # Stage failures are recorded by the monitor.

        analytics = None

        report = monitor.finish()

        # Handle unexpected errors outside monitored stages.

        if report["status"] != "failed":

            report["status"] = "failed"
            report["error"] = str(error)

        PipelineRepository.finish_run(report)

        save_execution_report(report)

        return {
            "execution": report,
            "analytics": None
        }

    # Finalize the successful execution.

    report = monitor.finish()

    # Persist execution status and all stage logs.

    PipelineRepository.finish_run(report)

    # Retain JSON execution reports as secondary exports.

    save_execution_report(report)

    return {
        "execution": report,
        "analytics": analytics
    }


def print_execution_report(result):
    """Display pipeline execution results in the terminal."""

    report = result["execution"]

    print()
    print("=" * 72)
    print("FLEETTRACK DATA PROCESSING PIPELINE")
    print("=" * 72)

    print(f"Run ID: {report['run_id']}")
    print(f"Started: {report['started_at']}")
    print(f"Finished: {report['finished_at']}")
    print(f"Status: {report['status'].upper()}")

    print("-" * 72)

    print(
        f"{'Stage':<12}"
        f"{'Input':>8}"
        f"{'Output':>8}"
        f"{'Rejected':>10}"
        f"{'Time (ms)':>14}"
        f"{'Status':>12}"
    )

    print("-" * 72)

    for stage in report["stages"]:

        print(
            f"{stage['stage']:<12}"
            f"{stage['input_count']:>8}"
            f"{stage['output_count']:>8}"
            f"{stage['rejected_count']:>10}"
            f"{stage['duration_ms']:>14.3f}"
            f"{stage['status']:>12}"
        )

    print("-" * 72)

    print(
        "Successful stages:",
        report["successful_stages"]
    )

    print(
        "Failed stages:",
        report["failed_stages"]
    )

    print(
        f"Total duration: "
        f"{report['duration_ms']:.3f} ms"
    )

    if result["analytics"] is not None:

        summary = result["analytics"]["summary"]

        print()
        print("ANALYTICS SUMMARY")
        print("-" * 72)

        print(
            "Total records:",
            summary["total_records"]
        )

        print(
            f"Fuel expenses: "
            f"PHP {summary['fuel_expense']:,.2f}"
        )

        print(
            f"Maintenance expenses: "
            f"PHP {summary['maintenance_expense']:,.2f}"
        )

        print(
            f"Combined expenses: "
            f"PHP {summary['combined_expense']:,.2f}"
        )

        print(
            "Totals verified:",
            summary["totals_verified"]
        )

    if report["error"]:

        print()
        print("Pipeline error:", report["error"])

    print()
    print("Execution report:", REPORT_FILE)
    print("=" * 72)


def main():
    """Run the pipeline from the command line."""

    from app import app

    try:

        with app.app_context():

            result = run_pipeline()

            print_execution_report(result)

        return (
            0
            if result["execution"]["status"] == "success"
            else 1
        )

    except Exception as error:

        print("Pipeline execution failed:", error)

        return 1


if __name__ == "__main__":

    raise SystemExit(main())
