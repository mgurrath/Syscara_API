from dataclasses import dataclass
from typing import Optional, Sequence


@dataclass
class ERPJobError(Exception):
    """Base error for ERP job handling."""
    message: str
    job_name: Optional[str] = None
    cmd: Optional[Sequence[str]] = None
    returncode: Optional[int] = None
    stdout: Optional[str] = None
    stderr: Optional[str] = None

    def __str__(self) -> str:
        parts = [self.message]
        if self.job_name:
            parts.append(f"job={self.job_name}")
        if self.returncode is not None:
            parts.append(f"rc={self.returncode}")
        return " | ".join(parts)


class ERPJobConfigError(ERPJobError):
    """Raised when job_name/spec/config is invalid."""


class ERPJobExecutionError(ERPJobError):
    """Raised when the ERP bat/exe returns a non-zero exit code."""