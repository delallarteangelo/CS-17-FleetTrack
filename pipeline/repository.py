"""Database persistence for FleetTrack pipeline executions."""

import json
import sqlite3

from database.db import get_db
from services.exceptions import PipelineError


class PipelineRepository:
    """Manage pipeline execution records and analytics."""

    @staticmethod
    def create_run(run_id, started_at):
        """Register a new pipeline execution."""

        db = get_db()

        try:
            with db:
                db.execute("""
                    INSERT INTO pipeline_runs (
                        run_id,
                        started_at,
                        status
                    )
                    VALUES (?, ?, 'running')
                """, (run_id, started_at))

        except sqlite3.Error as error:
            raise PipelineError(
                "Repository",
                "Unable to create pipeline execution."
            ) from error

    @staticmethod
    def save_results(run_id, analytics):
        """Persist processed analytics for a specific run."""

        db = get_db()

        try:
            summary = analytics["summary"]

            payload = json.dumps(
                analytics,
                ensure_ascii=False,
                allow_nan=False
            )

            with db:
                run = db.execute("""
                    SELECT status
                    FROM pipeline_runs
                    WHERE run_id = ?
                """, (run_id,)).fetchone()

                if run is None or run["status"] != "running":
                    raise PipelineError(
                        "Repository",
                        "Results require an active pipeline run."
                    )

                db.execute("""
                    INSERT INTO pipeline_results (
                        run_id,
                        generated_at,
                        schema_version,
                        record_count,
                        rejected_count,
                        fuel_expense,
                        maintenance_expense,
                        combined_expense,
                        totals_verified,
                        analytics_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    run_id,
                    analytics["generated_at"],
                    analytics["schema_version"],
                    analytics["record_count"],
                    analytics["rejected_count"],
                    summary["fuel_expense"],
                    summary["maintenance_expense"],
                    summary["combined_expense"],
                    int(summary["totals_verified"]),
                    payload
                ))

        except (
            sqlite3.Error,
            KeyError,
            TypeError,
            ValueError
        ) as error:
            raise PipelineError(
                "Repository",
                "Unable to save pipeline analytics."
            ) from error

    @staticmethod
    def finish_run(report):
        """Persist stage logs and final execution status."""

        db = get_db()

        try:
            run_id = report["run_id"]

            with db:
                db.execute("BEGIN IMMEDIATE")

                run = db.execute("""
                    SELECT status
                    FROM pipeline_runs
                    WHERE run_id = ?
                """, (run_id,)).fetchone()

                if run is None or run["status"] != "running":
                    raise PipelineError(
                        "Repository",
                        "Pipeline run is missing or already finalized."
                    )

                if report["status"] not in ("success", "failed"):
                    raise PipelineError(
                        "Repository",
                        "Invalid final execution status."
                    )

                if report["status"] == "success":

                    result = db.execute("""
                        SELECT totals_verified
                        FROM pipeline_results
                        WHERE run_id = ?
                    """, (run_id,)).fetchone()

                    if (
                        result is None
                        or result["totals_verified"] != 1
                        or report["successful_stages"] != 6
                        or report["failed_stages"] != 0
                        or len(report["stages"]) != 6
                    ):
                        raise PipelineError(
                            "Repository",
                            "Cannot finalize incomplete execution."
                        )

                for order, stage in enumerate(
                    report["stages"], start=1
                ):

                    db.execute("""
                        INSERT INTO pipeline_stage_logs (
                            run_id,
                            stage_order,
                            stage_name,
                            started_at,
                            finished_at,
                            input_count,
                            output_count,
                            rejected_count,
                            duration_ms,
                            status,
                            error
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        run_id,
                        order,
                        stage["stage"],
                        stage["started_at"],
                        stage["finished_at"],
                        stage["input_count"],
                        stage["output_count"],
                        stage["rejected_count"],
                        stage["duration_ms"],
                        stage["status"],
                        stage.get("error")
                    ))

                if report["status"] == "failed":

                    db.execute("""
                        DELETE FROM pipeline_results
                        WHERE run_id = ?
                    """, (run_id,))

                db.execute("""
                    UPDATE pipeline_runs
                    SET finished_at = ?,
                        duration_ms = ?,
                        status = ?,
                        total_stages = ?,
                        successful_stages = ?,
                        failed_stages = ?,
                        error = ?
                    WHERE run_id = ?
                """, (
                    report["finished_at"],
                    report["duration_ms"],
                    report["status"],
                    report["total_stages"],
                    report["successful_stages"],
                    report["failed_stages"],
                    report.get("error"),
                    run_id
                ))

        except (
            sqlite3.Error,
            KeyError,
            TypeError,
            ValueError
        ) as error:
            raise PipelineError(
                "Repository",
                "Unable to finalize pipeline execution."
            ) from error

    @staticmethod
    def get_execution(run_id):
        """Retrieve an execution and its stage metrics."""

        db = get_db()

        try:
            run = db.execute("""
                SELECT *
                FROM pipeline_runs
                WHERE run_id = ?
            """, (run_id,)).fetchone()

            if run is None:
                return None

            report = dict(run)

            stages = db.execute("""
                SELECT
                    stage_name AS stage,
                    started_at,
                    finished_at,
                    input_count,
                    output_count,
                    rejected_count,
                    duration_ms,
                    status,
                    error
                FROM pipeline_stage_logs
                WHERE run_id = ?
                ORDER BY stage_order
            """, (run_id,)).fetchall()

            report["stages"] = [
                dict(stage) for stage in stages
            ]

            return report

        except sqlite3.Error as error:
            raise PipelineError(
                "Repository",
                "Unable to retrieve pipeline execution."
            ) from error

    @classmethod
    def get_latest_execution(cls):
        """Retrieve the most recently started finalized run."""

        db = get_db()

        try:
            run = db.execute("""
                SELECT run_id
                FROM pipeline_runs
                WHERE status IN ('success', 'failed')
                ORDER BY started_at DESC, run_id DESC
                LIMIT 1
            """).fetchone()

            if run is None:
                return None

            return cls.get_execution(run["run_id"])

        except sqlite3.Error as error:
            raise PipelineError(
                "Repository",
                "Unable to retrieve latest execution."
            ) from error

    @staticmethod
    def get_results(run_id, allow_running=False):
        """Retrieve analytics associated with an exact run."""

        db = get_db()

        try:
            result = db.execute("""
                SELECT
                    results.analytics_json,
                    runs.status
                FROM pipeline_results AS results
                INNER JOIN pipeline_runs AS runs
                    ON results.run_id = runs.run_id
                WHERE results.run_id = ?
            """, (run_id,)).fetchone()

            if result is None:
                return None

            allowed_statuses = {"success"}

            if allow_running:
                allowed_statuses.add("running")

            if result["status"] not in allowed_statuses:
                return None

            analytics = json.loads(
                result["analytics_json"]
            )

            if not isinstance(analytics, dict):
                raise ValueError("Invalid analytics format.")

            return analytics

        except (
            sqlite3.Error,
            ValueError,
            TypeError
        ) as error:
            raise PipelineError(
                "Repository",
                "Unable to retrieve pipeline analytics."
            ) from error