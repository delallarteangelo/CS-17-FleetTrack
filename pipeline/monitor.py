"""Execution monitoring for the FleetTrack data pipeline."""

from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

from services.exceptions import PipelineError


class PipelineMonitor:
    """Track pipeline execution and individual stage metrics."""

    def __init__(self):

        self.__run_id = uuid4().hex

        self.__started_at = datetime.now(
            timezone.utc
        ).isoformat()

        self.__started_timer = perf_counter()

        self.__finished_at = None

        self.__duration_ms = None

        self.__status = "running"

        self.__stages = []

        self.__error = None

    @property
    def run_id(self):
        """Return the unique execution identifier."""

        return self.__run_id

    def run_stage(
        self,
        stage_name,
        function,
        *args,
        input_count=0,
        **kwargs
    ):
        """Execute a pipeline stage and record its metrics."""

        if self.__status != "running":

            raise PipelineError(
                "Monitor",
                "Cannot execute a stage after the run ends."
            )

        started_at = datetime.now(
            timezone.utc
        ).isoformat()

        started_timer = perf_counter()

        metrics = {
            "stage": stage_name,
            "started_at": started_at,
            "input_count": input_count,
            "output_count": 0,
            "rejected_count": 0,
            "status": "running",
            "error": None
        }

        try:

            result = function(*args, **kwargs)

            if not isinstance(result, dict):

                raise PipelineError(
                    stage_name,
                    "Stage must return a dictionary."
                )

            metrics["output_count"] = result.get(
                "record_count",
                0
            )

            metrics["rejected_count"] = result.get("rejected_count", 0) if stage_name == "Validate" else 0

            metrics["status"] = "success"

            return result

        except Exception as error:

            metrics["status"] = "failed"

            metrics["error"] = str(error)

            self.__status = "failed"

            self.__error = str(error)

            raise

        finally:

            metrics["finished_at"] = datetime.now(
                timezone.utc
            ).isoformat()

            metrics["duration_ms"] = round(
                (perf_counter() - started_timer) * 1000,
                3
            )

            self.__stages.append(metrics)

    def finish(self):
        """Finalize the pipeline execution."""

        if self.__finished_at is None:

            self.__finished_at = datetime.now(
                timezone.utc
            ).isoformat()

            self.__duration_ms = round(
                (
                    perf_counter() -
                    self.__started_timer
                ) * 1000,
                3
            )

            if self.__status == "running":

                self.__status = "success"

        return self.get_report()

    def get_report(self):
        """Return execution metrics as a dictionary."""

        successful_stages = sum(
            1
            for stage in self.__stages
            if stage["status"] == "success"
        )

        failed_stages = sum(
            1
            for stage in self.__stages
            if stage["status"] == "failed"
        )

        return {
            "run_id": self.__run_id,
            "started_at": self.__started_at,
            "finished_at": self.__finished_at,
            "duration_ms": self.__duration_ms,
            "status": self.__status,
            "total_stages": len(self.__stages),
            "successful_stages": successful_stages,
            "failed_stages": failed_stages,
            "error": self.__error,
            "stages": [
                stage.copy()
                for stage in self.__stages
            ]
        }
