from __future__ import annotations

import argparse

from .agent import JobSearchAgent
from .models import Job, JobPriority, JobStatus
from .providers import DemoJobProvider
from .storage import JsonJobStore


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Search for and track jobs")
    commands = parser.add_subparsers(dest="command", required=True)

    search = commands.add_parser("search", help="Search and save matching jobs")
    search.add_argument("--query", required=True, help="Keywords to search for")
    search.add_argument("--location", help="Optional location filter")
    search.add_argument("--limit", type=int, help="Maximum results to save")

    list_command = commands.add_parser("list", help="List tracked jobs")
    list_command.add_argument("--status", choices=[item.value for item in JobStatus])
    list_command.add_argument("--sort-priority", action="store_true")
    list_command.add_argument("--sort-deadline", action="store_true")
    list_command.add_argument("--sort-score", action="store_true")
    list_command.add_argument("--company", help="Filter by company name")
    list_command.add_argument("--tag", help="Filter by tag")
    list_command.add_argument("--query", help="Search tracked job text")
    list_command.add_argument("--min-score", type=int, help="Minimum match score")
    list_command.add_argument("--source", help="Filter by source")
    list_command.add_argument("--follow-up-before", help="Latest follow-up date")
    list_command.add_argument("--interview-before", help="Latest interview date")

    commands.add_parser("summary", help="Count jobs by status")
    commands.add_parser("overdue", help="List jobs past their deadline")

    update = commands.add_parser("update", help="Update a tracked job")
    update.add_argument("job_id")
    update.add_argument("--status", required=True, choices=[item.value for item in JobStatus])
    update.add_argument("--notes")

    priority = commands.add_parser("priority", help="Set a job priority")
    priority.add_argument("job_id")
    priority.add_argument(
        "--level", required=True, choices=[item.value for item in JobPriority]
    )

    score = commands.add_parser("score", help="Set a job match score")
    score.add_argument("job_id")
    score.add_argument("--value", required=True, type=int, help="Score from 0 to 100")

    source = commands.add_parser("source", help="Set a job source")
    source.add_argument("job_id")
    source.add_argument("--name", required=True, help="Source name")

    contact = commands.add_parser("contact", help="Set recruiter contact details")
    contact.add_argument("job_id")
    contact.add_argument("--name", default="", help="Recruiter name")
    contact.add_argument("--email", default="", help="Recruiter email")

    deadline = commands.add_parser("deadline", help="Set a job deadline")
    deadline.add_argument("job_id")
    deadline_value = deadline.add_mutually_exclusive_group(required=True)
    deadline_value.add_argument("--date", help="Deadline in YYYY-MM-DD format")
    deadline_value.add_argument("--clear", action="store_true", help="Remove deadline")

    follow_up = commands.add_parser("follow-up", help="Set a follow-up date")
    follow_up.add_argument("job_id")
    follow_up_value = follow_up.add_mutually_exclusive_group(required=True)
    follow_up_value.add_argument("--date", help="Date in YYYY-MM-DD format")
    follow_up_value.add_argument("--clear", action="store_true", help="Remove date")

    applied = commands.add_parser("applied", help="Set the application date")
    applied.add_argument("job_id")
    applied_value = applied.add_mutually_exclusive_group(required=True)
    applied_value.add_argument("--date", help="Date in YYYY-MM-DD format")
    applied_value.add_argument("--clear", action="store_true", help="Remove date")

    interview = commands.add_parser("interview", help="Schedule an interview")
    interview.add_argument("job_id")
    interview_value = interview.add_mutually_exclusive_group(required=True)
    interview_value.add_argument("--date", help="Date in YYYY-MM-DD format")
    interview_value.add_argument("--clear", action="store_true", help="Remove schedule")
    interview.add_argument("--format", default="", help="Phone, video, or onsite")

    salary = commands.add_parser("salary", help="Set a compensation range")
    salary.add_argument("job_id")
    salary.add_argument("--range", required=True, help="Salary or compensation range")

    work_mode = commands.add_parser("work-mode", help="Set the work arrangement")
    work_mode.add_argument("job_id")
    work_mode.add_argument(
        "--value", required=True, choices=["remote", "hybrid", "onsite"]
    )

    tag = commands.add_parser("tag", help="Add a tag to a job")
    tag.add_argument("job_id")
    tag.add_argument("tag")

    untag = commands.add_parser("untag", help="Remove a tag from a job")
    untag.add_argument("job_id")
    untag.add_argument("tag")

    remove = commands.add_parser("remove", help="Remove a tracked job")
    remove.add_argument("job_id")

    export = commands.add_parser("export", help="Export tracked jobs to CSV")
    export.add_argument("--output", default="jobs.csv", help="Output CSV path")
    export.add_argument("--status", choices=[item.value for item in JobStatus])
    export.add_argument("--company", help="Filter by company name")
    export.add_argument("--tag", help="Filter by tag")
    export.add_argument("--min-score", type=int, help="Minimum match score")
    export.add_argument("--source", help="Filter by source")
    return parser


def print_jobs(jobs: list[Job]) -> None:
    if not jobs:
        print("No jobs found.")
        return
    for job in jobs:
        print(
            f"[{job.status.value}/{job.priority.value}] "
            f"{job.id}: {job.title} at {job.company}"
        )
        print(f"  {job.location} | {job.url}")
        if job.source:
            print(f"  Source: {job.source}")
        if job.contact_name or job.contact_email:
            details = " | ".join(filter(None, (job.contact_name, job.contact_email)))
            print(f"  Contact: {details}")
        if job.notes:
            print(f"  Notes: {job.notes}")
        if job.deadline:
            print(f"  Deadline: {job.deadline}")
        if job.applied_date:
            print(f"  Applied: {job.applied_date}")
        if job.follow_up_date:
            print(f"  Follow up: {job.follow_up_date}")
        if job.interview_date:
            suffix = f" ({job.interview_format})" if job.interview_format else ""
            print(f"  Interview: {job.interview_date}{suffix}")
        if job.salary_range:
            print(f"  Salary: {job.salary_range}")
        if job.work_arrangement:
            print(f"  Work mode: {job.work_arrangement}")
        if job.tags:
            print(f"  Tags: {', '.join(job.tags)}")
        if job.match_score:
            print(f"  Match: {job.match_score}/100")


def main() -> None:
    args = build_parser().parse_args()
    agent = JobSearchAgent(DemoJobProvider(), JsonJobStore())

    try:
        if args.command == "search":
            jobs = agent.search_and_save(args.query, args.location, args.limit)
            print_jobs(jobs)
        elif args.command == "list":
            status = JobStatus(args.status) if args.status else None
            print_jobs(agent.list_jobs(
                status=status,
                sort_priority=args.sort_priority,
                sort_deadline=args.sort_deadline,
                company=args.company,
                tag=args.tag,
                query=args.query,
                sort_score=args.sort_score,
                min_score=args.min_score,
                source=args.source,
                follow_up_before=args.follow_up_before,
                interview_before=args.interview_before,
            ))
        elif args.command == "summary":
            for status, count in agent.status_summary().items():
                print(f"{status}: {count}")
        elif args.command == "overdue":
            print_jobs(agent.overdue_jobs())
        elif args.command == "update":
            job = agent.update_job(args.job_id, JobStatus(args.status), args.notes)
            print_jobs([job])
        elif args.command == "priority":
            job = agent.update_priority(args.job_id, JobPriority(args.level))
            print(f"Priority for {job.id}: {job.priority.value}")
        elif args.command == "score":
            job = agent.update_match_score(args.job_id, args.value)
            print(f"Match score for {job.id}: {job.match_score}")
        elif args.command == "source":
            job = agent.update_source(args.job_id, args.name)
            print(f"Source for {job.id}: {job.source}")
        elif args.command == "contact":
            job = agent.update_contact(args.job_id, args.name, args.email)
            print_jobs([job])
        elif args.command == "deadline":
            job = agent.update_deadline(args.job_id, "" if args.clear else args.date)
            print(f"Deadline for {job.id}: {job.deadline or 'none'}")
        elif args.command == "follow-up":
            job = agent.update_follow_up(args.job_id, "" if args.clear else args.date)
            print(f"Follow-up for {job.id}: {job.follow_up_date or 'none'}")
        elif args.command == "applied":
            job = agent.update_application_date(args.job_id, "" if args.clear else args.date)
            print(f"Application date for {job.id}: {job.applied_date or 'none'}")
        elif args.command == "interview":
            job = agent.update_interview(
                args.job_id, "" if args.clear else args.date, args.format
            )
            print_jobs([job])
        elif args.command == "salary":
            job = agent.update_salary(args.job_id, args.range)
            print_jobs([job])
        elif args.command == "work-mode":
            job = agent.update_work_arrangement(args.job_id, args.value)
            print_jobs([job])
        elif args.command == "tag":
            job = agent.add_tag(args.job_id, args.tag)
            print(f"Tags for {job.id}: {', '.join(job.tags)}")
        elif args.command == "untag":
            job = agent.remove_tag(args.job_id, args.tag)
            print(f"Tags for {job.id}: {', '.join(job.tags) or 'none'}")
        elif args.command == "remove":
            job = agent.remove_job(args.job_id)
            print(f"Removed {job.id}: {job.title}")
        elif args.command == "export":
            status = JobStatus(args.status) if args.status else None
            output = agent.export_csv(
                args.output, status, args.company, args.tag, args.min_score,
                args.source,
            )
            print(f"Exported jobs to {output}")
    except ValueError as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
