from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class JobPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass
class Job:
    id: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    source: str = ""
    contact_name: str = ""
    contact_email: str = ""
    status: JobStatus = JobStatus.SAVED
    priority: JobPriority = JobPriority.MEDIUM
    match_score: int = 0
    deadline: str = ""
    applied_date: str = ""
    follow_up_date: str = ""
    interview_date: str = ""
    interview_format: str = ""
    salary_range: str = ""
    work_arrangement: str = ""
    tags: list[str] = field(default_factory=list)
    notes: str = ""
    created_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        result = asdict(self)
        result["status"] = self.status.value
        result["priority"] = self.priority.value
        return result

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Job":
        values = data.copy()
        values["status"] = JobStatus(values.get("status", JobStatus.SAVED.value))
        values["priority"] = JobPriority(
            values.get("priority", JobPriority.MEDIUM.value)
        )
        return cls(**values)
