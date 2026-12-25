from __future__ import annotations

from typing import Optional, Protocol

from .models import Job


class JobProvider(Protocol):
    """Contract implemented by each job source."""

    def search(self, query: str, location: Optional[str] = None) -> list[Job]:
        """Return normalized jobs matching the supplied filters."""


class DemoJobProvider:
    """In-memory provider that makes the starter usable without API keys."""

    _jobs = (
        Job(
            id="demo-001",
            title="Python Developer",
            company="Example Labs",
            location="Remote",
            url="https://example.com/jobs/demo-001",
            description="Build Python services and automation tools.",
            source="Example Careers",
        ),
        Job(
            id="demo-002",
            title="AI Engineer",
            company="Sample Systems",
            location="Paris, France",
            url="https://example.com/jobs/demo-002",
            description="Develop and evaluate practical AI agents.",
            source="Sample Jobs",
        ),
        Job(
            id="demo-003",
            title="Frontend Developer",
            company="Demo Studio",
            location="Remote",
            url="https://example.com/jobs/demo-003",
            description="Create accessible web interfaces with TypeScript.",
            source="Demo Careers",
        ),
    )

    def search(self, query: str, location: Optional[str] = None) -> list[Job]:
        terms = query.lower().split()
        location_filter = location.lower() if location else None
        matches: list[Job] = []

        for job in self._jobs:
            searchable = f"{job.title} {job.company} {job.description}".lower()
            if terms and not all(term in searchable for term in terms):
                continue
            if location_filter and location_filter not in job.location.lower():
                continue
            matches.append(Job.from_dict(job.to_dict()))

        return matches
