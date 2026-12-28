from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import Optional

from .models import Job, JobPriority, JobStatus
from .providers import JobProvider
from .storage import JsonJobStore


class JobSearchAgent:
    def __init__(self, provider: JobProvider, store: JsonJobStore) -> None:
        self.provider = provider
        self.store = store

    def search_and_save(
        self,
        query: str,
        location: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> list[Job]:
        found = self.provider.search(query, location)
        if limit is not None:
            found = found[:limit]
        tracked = {job.id: job for job in self.store.load()}
        for job in found:
            tracked.setdefault(job.id, job)
        self.store.save(list(tracked.values()))
        return found

    def list_jobs(
        self,
        status: Optional[JobStatus] = None,
        sort_priority: bool = False,
        sort_deadline: bool = False,
        company: Optional[str] = None,
        tag: Optional[str] = None,
        query: Optional[str] = None,
        sort_score: bool = False,
        min_score: Optional[int] = None,
        source: Optional[str] = None,
        follow_up_before: Optional[str] = None,
        interview_before: Optional[str] = None,
    ) -> list[Job]:
        jobs = self.store.load()
        jobs = [job for job in jobs if status is None or job.status == status]
        if company:
            company_filter = company.lower()
            jobs = [job for job in jobs if company_filter in job.company.lower()]
        if source:
            source_filter = source.lower()
            jobs = [job for job in jobs if source_filter in job.source.lower()]
        if tag:
            tag_filter = tag.lower()
            jobs = [
                job for job in jobs
                if tag_filter in {item.lower() for item in job.tags}
            ]
        if query:
            terms = query.lower().split()
            jobs = [
                job for job in jobs
                if all(term in " ".join((
                    job.title, job.company, job.location, job.description,
                    job.notes, " ".join(job.tags),
                )).lower() for term in terms)
            ]
        if min_score is not None:
            jobs = [job for job in jobs if job.match_score >= min_score]
        if follow_up_before:
            try:
                date.fromisoformat(follow_up_before)
            except ValueError as error:
                raise ValueError("Follow-up filter must use YYYY-MM-DD format") from error
            jobs = [
                job for job in jobs
                if job.follow_up_date and job.follow_up_date <= follow_up_before
            ]
        if interview_before:
            try:
                date.fromisoformat(interview_before)
            except ValueError as error:
                raise ValueError("Interview filter must use YYYY-MM-DD format") from error
            jobs = [
                job for job in jobs
                if job.interview_date and job.interview_date <= interview_before
            ]
        if sort_priority:
            rank = {JobPriority.HIGH: 0, JobPriority.MEDIUM: 1, JobPriority.LOW: 2}
            jobs.sort(key=lambda job: rank[job.priority])
        if sort_deadline:
            jobs.sort(key=lambda job: (not bool(job.deadline), job.deadline))
        if sort_score:
            jobs.sort(key=lambda job: job.match_score, reverse=True)
        return jobs

    def status_summary(self) -> dict[str, int]:
        summary = {status.value: 0 for status in JobStatus}
        for job in self.store.load():
            summary[job.status.value] += 1
        return summary

    def overdue_jobs(self, today: Optional[date] = None) -> list[Job]:
        reference = today or date.today()
        return [
            job
            for job in self.store.load()
            if job.deadline and date.fromisoformat(job.deadline) < reference
        ]

    def update_job(
        self,
        job_id: str,
        status: JobStatus,
        notes: Optional[str] = None,
    ) -> Job:
        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.status = status
                if notes is not None:
                    job.notes = notes
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_priority(self, job_id: str, priority: JobPriority) -> Job:
        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.priority = priority
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_match_score(self, job_id: str, score: int) -> Job:
        if not 0 <= score <= 100:
            raise ValueError("Match score must be between 0 and 100")

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.match_score = score
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_source(self, job_id: str, source: str) -> Job:
        source = source.strip()
        if not source:
            raise ValueError("Source cannot be empty")

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.source = source
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_contact(self, job_id: str, name: str, email: str) -> Job:
        name, email = name.strip(), email.strip()
        if not name and not email:
            raise ValueError("Contact name or email is required")

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.contact_name = name
                job.contact_email = email
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_deadline(self, job_id: str, deadline: str) -> Job:
        if deadline:
            try:
                date.fromisoformat(deadline)
            except ValueError as error:
                raise ValueError("Deadline must use YYYY-MM-DD format") from error

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.deadline = deadline
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_follow_up(self, job_id: str, follow_up_date: str) -> Job:
        if follow_up_date:
            try:
                date.fromisoformat(follow_up_date)
            except ValueError as error:
                raise ValueError("Follow-up date must use YYYY-MM-DD format") from error

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.follow_up_date = follow_up_date
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_application_date(self, job_id: str, applied_date: str) -> Job:
        if applied_date:
            try:
                date.fromisoformat(applied_date)
            except ValueError as error:
                raise ValueError("Application date must use YYYY-MM-DD format") from error

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.applied_date = applied_date
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_interview(
        self, job_id: str, interview_date: str, interview_format: str = ""
    ) -> Job:
        if interview_date:
            try:
                date.fromisoformat(interview_date)
            except ValueError as error:
                raise ValueError("Interview date must use YYYY-MM-DD format") from error

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.interview_date = interview_date
                job.interview_format = interview_format.strip()
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_salary(self, job_id: str, salary_range: str) -> Job:
        salary_range = salary_range.strip()
        if not salary_range:
            raise ValueError("Salary range cannot be empty")

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.salary_range = salary_range
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def update_work_arrangement(self, job_id: str, arrangement: str) -> Job:
        arrangement = arrangement.strip().lower()
        if arrangement not in {"remote", "hybrid", "onsite"}:
            raise ValueError("Arrangement must be remote, hybrid, or onsite")

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                job.work_arrangement = arrangement
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def add_tag(self, job_id: str, tag: str) -> Job:
        tag = tag.strip()
        if not tag:
            raise ValueError("Tag cannot be empty")

        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                if tag.lower() not in {item.lower() for item in job.tags}:
                    job.tags.append(tag)
                    self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def remove_tag(self, job_id: str, tag: str) -> Job:
        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                for existing in job.tags:
                    if existing.lower() == tag.strip().lower():
                        job.tags.remove(existing)
                        self.store.save(jobs)
                        return job
                raise ValueError(f"Tag not found: {tag}")
        raise ValueError(f"Job not found: {job_id}")

    def remove_job(self, job_id: str) -> Job:
        jobs = self.store.load()
        for job in jobs:
            if job.id == job_id:
                jobs.remove(job)
                self.store.save(jobs)
                return job
        raise ValueError(f"Job not found: {job_id}")

    def export_csv(
        self,
        path: str = "jobs.csv",
        status: Optional[JobStatus] = None,
        company: Optional[str] = None,
        tag: Optional[str] = None,
        min_score: Optional[int] = None,
        source: Optional[str] = None,
    ) -> Path:
        output = Path(path)
        output.parent.mkdir(parents=True, exist_ok=True)
        jobs = self.list_jobs(
            status=status, company=company, tag=tag, min_score=min_score,
            source=source,
        )
        with output.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=Job.__dataclass_fields__.keys())
            writer.writeheader()
            for job in jobs:
                row = job.to_dict()
                row["tags"] = ";".join(job.tags)
                writer.writerow(row)
        return output
