"""Stage 5: Store processed fleet analytics in SQLite and JSON."""

import json
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path

from pipeline.repository import PipelineRepository
from services.exceptions import PipelineError


OUTPUT_DIR = Path(__file__).resolve().parent / "output"

RESULT_FILE = OUTPUT_DIR / "latest_results.json"


def store_data(data, output_path=None, *, run_id=None):
    """Persist analytics and create an atomic JSON export."""

    temporary_path = None

    try:

        if not isinstance(data, dict):
            raise ValueError("Analytics must be a dictionary.")

        required_fields = {
            "summary",
            "monthly_expenses",
            "vehicle_expenses",
            "record_count",
            "rejected_count",
            "rejected_records"
        }

        if not required_fields.issubset(data):
            raise ValueError("Analytics payload is incomplete.")

        record_count = data["record_count"]
        rejected_count = data["rejected_count"]

        if type(record_count) is not int or record_count < 0:
            raise ValueError("Invalid record count.")

        if type(rejected_count) is not int or rejected_count < 0:
            raise ValueError("Invalid rejected record count.")

        summary = data["summary"]

        if not isinstance(summary, dict):
            raise ValueError("Invalid analytics summary.")

        if summary.get("total_records") != record_count:
            raise ValueError("Analytics record counts do not match.")

        if summary.get("totals_verified") is not True:
            raise ValueError("Analytics totals are not verified.")

        destination = (
            Path(output_path)
            if output_path is not None
            else RESULT_FILE
        )

        payload = {
            **data,
            "schema_version": 1,
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        if run_id is not None:

            if not isinstance(run_id, str) or not run_id.strip():
                raise ValueError("Invalid pipeline run ID.")

            payload["run_id"] = run_id

        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=".pipeline_",
            suffix=".tmp",
            delete=False
        ) as file:

            temporary_path = Path(file.name)

            json.dump(
                payload,
                file,
                indent=4,
                ensure_ascii=False,
                allow_nan=False
            )

            file.flush()

            os.fsync(file.fileno())

        file_size = temporary_path.stat().st_size

        # Persist analytics in SQLite when a run ID is provided.

        if run_id is not None:

            PipelineRepository.save_results(
                run_id,
                payload
            )

        # Publish the JSON export only after database storage succeeds.

        os.replace(
            temporary_path,
            destination
        )

        return {
            "run_id": run_id,
            "database_stored": run_id is not None,
            "file_path": str(destination.resolve()),
            "file_name": destination.name,
            "file_size_bytes": file_size,
            "generated_at": payload["generated_at"],
            "input_count": record_count,
            "record_count": record_count,
            "rejected_count": rejected_count,
            "status": "success"
        }

    except PipelineError as error:

        raise PipelineError(
            "Store",
            f"Database persistence failed: {error}"
        ) from error

    except (
        OSError,
        TypeError,
        ValueError,
        KeyError
    ) as error:

        raise PipelineError(
            "Store",
            f"Unable to save pipeline results: {error}"
        ) from error

    finally:

        if temporary_path is not None:

            try:
                temporary_path.unlink(missing_ok=True)

            except OSError:
                pass