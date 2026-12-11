"""FleetTrack data pipeline monitoring routes."""

from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, flash, current_app

from routes.auth import role_required
from pipeline.repository import PipelineRepository
from pipeline.serve import serve_data
from services.exceptions import PipelineError


pipeline_bp = Blueprint("pipeline", __name__)


# Pipeline stage definitions

STAGE_DEFINITIONS = [
    (
        "Acquire",
        "bi-database",
        "Retrieve fuel and maintenance records."
    ),
    (
        "Validate",
        "bi-shield-check",
        "Check record integrity and reject invalid data."
    ),
    (
        "Clean",
        "bi-funnel",
        "Normalize values and standardize records."
    ),
    (
        "Process",
        "bi-cpu",
        "Calculate fleet expense analytics."
    ),
    (
        "Store",
        "bi-floppy",
        "Save processed results and analytics."
    ),
    (
        "Serve",
        "bi-bar-chart-line",
        "Prepare verified results for visualization."
    ),
]


def load_execution_report():
    """Retrieve the latest finalized execution from SQLite."""

    return PipelineRepository.get_latest_execution()


def build_stage_details(execution):
    """Combine stage definitions with execution metrics."""

    recorded_stages = {}

    if execution:
        recorded_stages = {
            stage["stage"]: stage
            for stage in execution["stages"]
        }

    stages = []

    for name, icon, description in STAGE_DEFINITIONS:

        recorded = recorded_stages.get(name, {})

        stages.append({
            "name": name,
            "icon": icon,
            "description": description,
            "status": recorded.get(
                "status", "pending"
            ),
            "input_count": recorded.get(
                "input_count", 0
            ),
            "output_count": recorded.get(
                "output_count", 0
            ),
            "rejected_count": recorded.get(
                "rejected_count", 0
            ),
            "duration_ms": recorded.get(
                "duration_ms"
            ),
            "error": f"{name} stage failed." if recorded.get("error") else None,
        })

    return stages


def load_verified_analytics(execution):
    """Retrieve verified analytics for the exact execution."""

    if not execution:
        return None

    if execution["status"] != "success":
        return None

    analytics = serve_data(
        run_id=execution["run_id"]
    )

    generated_at = datetime.fromisoformat(
        analytics["generated_at"]
    )

    started_at = datetime.fromisoformat(
        execution["started_at"]
    )

    finished_at = datetime.fromisoformat(
        execution["finished_at"]
    )

    if not started_at <= generated_at <= finished_at:

        raise PipelineError(
            "Serve",
            "Analytics do not match the execution period."
        )

    return analytics


@pipeline_bp.route("/pipeline", methods=["GET"])
@role_required("fleet_owner")
def pipeline_page():
    """Display the latest pipeline execution."""

    execution = None
    analytics = None
    error_message = None

    try:
        execution = load_execution_report()

        if execution:

            if execution["status"] == "failed":
                error_message = (
                    "The latest pipeline execution failed. Check the execution report and run again."
                )

            else:
                analytics = load_verified_analytics(
                    execution
                )

    except (PipelineError, ValueError, TypeError, KeyError):
        error_message = (
            "Pipeline results are currently unavailable. "
            "Run the pipeline again to regenerate them."
        )

    stages = build_stage_details(execution)

    rejected_count = next(
        (
            stage["rejected_count"]
            for stage in stages
            if stage["name"] == "Validate"
        ),
        0
    )

    return render_template(
        "pipeline.html",
        active_page="pipeline",
        execution=execution,
        analytics=analytics,
        stages=stages,
        rejected_count=rejected_count,
        error_message=error_message,
    )

@pipeline_bp.post("/pipeline/run")
@role_required("fleet_owner")
def execute_pipeline():
    """Run a fresh snapshot synchronously; CSRF protection is global."""
    from pipeline.run import run_pipeline
    try:
        result = run_pipeline()
        if result["execution"]["status"] != "success":
            flash("Pipeline execution failed. Review the stage status.", "error")
        else:
            flash("Pipeline completed. Analytics are up to date.", "success")
    except (PipelineError, OSError):
        current_app.logger.exception("Pipeline execution failed")
        flash("Unable to complete the pipeline. Check the server logs.", "error")
    return redirect(url_for("pipeline.pipeline_page"))
