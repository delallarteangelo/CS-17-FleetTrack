"""Custom exceptions used throughout FleetTrack."""


class FleetTrackError(Exception):
    """Base exception for all FleetTrack-specific errors."""

    pass


class DataValidationError(FleetTrackError):
    """Raised when input data fails validation."""

    pass


class InvalidExpenseError(DataValidationError):
    """Raised when an expense contains invalid values."""

    pass


class PipelineError(FleetTrackError):
    """Raised when a data processing pipeline stage fails."""

    def __init__(self, stage, message):
        self.stage = stage
        self.message = message

        super().__init__(f"[{stage}] {message}")


class ExternalAPIError(FleetTrackError):
    """Raised when an external API request fails."""

    pass


class FileProcessingError(FleetTrackError):
    """Raised when reading or writing a file fails."""

    pass
