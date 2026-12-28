import csv
import tempfile
from datetime import date
import unittest
from pathlib import Path

from job_agent.__main__ import build_parser
from job_agent.agent import JobSearchAgent
from job_agent.models import Job, JobPriority, JobStatus
from job_agent.providers import DemoJobProvider
from job_agent.storage import JsonJobStore


class JobSearchAgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        store = JsonJobStore(Path(self.temp_dir.name) / "jobs.json")
        self.agent = JobSearchAgent(DemoJobProvider(), store)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_job_priority_round_trips_through_dictionary(self) -> None:
        job = Job.from_dict({
            "id": "one", "title": "Engineer", "company": "Example",
            "location": "Remote", "url": "https://example.com",
            "priority": "high",
        })

        self.assertEqual(JobPriority.HIGH, job.priority)
        self.assertEqual("high", job.to_dict()["priority"])

    def test_job_deadline_round_trips_through_dictionary(self) -> None:
        job = Job.from_dict({
            "id": "one", "title": "Engineer", "company": "Example",
            "location": "Remote", "url": "https://example.com",
            "deadline": "2027-01-15",
        })

        self.assertEqual("2027-01-15", job.deadline)
        self.assertEqual("2027-01-15", job.to_dict()["deadline"])

    def test_job_tags_round_trip_through_dictionary(self) -> None:
        job = Job.from_dict({
            "id": "one", "title": "Engineer", "company": "Example",
            "location": "Remote", "url": "https://example.com",
            "tags": ["python", "remote"],
        })

        self.assertEqual(["python", "remote"], job.tags)
        self.assertEqual(["python", "remote"], job.to_dict()["tags"])

    def test_job_match_score_round_trips_through_dictionary(self) -> None:
        job = Job.from_dict({
            "id": "one", "title": "Engineer", "company": "Example",
            "location": "Remote", "url": "https://example.com",
            "match_score": 85,
        })

        self.assertEqual(85, job.match_score)
        self.assertEqual(85, job.to_dict()["match_score"])

    def test_job_source_round_trips_through_dictionary(self) -> None:
        job = Job.from_dict({
            "id": "one", "title": "Engineer", "company": "Example",
            "location": "Remote", "url": "https://example.com",
            "source": "Company Careers",
        })

        self.assertEqual("Company Careers", job.source)
        self.assertEqual("Company Careers", job.to_dict()["source"])

    def test_search_saves_and_deduplicates_jobs(self) -> None:
        first = self.agent.search_and_save("python developer", "remote")
        second = self.agent.search_and_save("python developer", "remote")

        self.assertEqual(1, len(first))
        self.assertEqual(1, len(second))
        self.assertEqual(1, len(self.agent.list_jobs()))

    def test_search_can_limit_results(self) -> None:
        found = self.agent.search_and_save("", limit=2)

        self.assertEqual(2, len(found))
        self.assertEqual(2, len(self.agent.list_jobs()))

    def test_update_changes_status_and_notes(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_job(
            "demo-002", JobStatus.APPLIED, "Applied today"
        )

        self.assertEqual(JobStatus.APPLIED, updated.status)
        self.assertEqual("Applied today", updated.notes)
        self.assertEqual(1, len(self.agent.list_jobs(JobStatus.APPLIED)))

    def test_update_priority_persists_change(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_priority("demo-002", JobPriority.HIGH)

        self.assertEqual(JobPriority.HIGH, updated.priority)
        self.assertEqual(JobPriority.HIGH, self.agent.list_jobs()[0].priority)

    def test_update_match_score_validates_and_persists(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_match_score("demo-002", 92)

        self.assertEqual(92, updated.match_score)
        self.assertEqual(92, self.agent.list_jobs()[0].match_score)
        with self.assertRaisesRegex(ValueError, "between 0 and 100"):
            self.agent.update_match_score("demo-002", 101)

    def test_update_source_validates_and_persists(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_source("demo-002", "  LinkedIn  ")

        self.assertEqual("LinkedIn", updated.source)
        self.assertEqual("LinkedIn", self.agent.list_jobs()[0].source)

    def test_source_command_parses_name(self) -> None:
        args = build_parser().parse_args([
            "source", "demo-002", "--name", "LinkedIn"
        ])

        self.assertEqual("LinkedIn", args.name)

    def test_update_contact_validates_and_persists(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_contact(
            "demo-002", "  Sam Recruiter  ", " sam@example.com "
        )

        self.assertEqual("Sam Recruiter", updated.contact_name)
        self.assertEqual("sam@example.com", self.agent.list_jobs()[0].contact_email)
        with self.assertRaisesRegex(ValueError, "name or email"):
            self.agent.update_contact("demo-002", "", "")

    def test_contact_command_parses_details(self) -> None:
        args = build_parser().parse_args([
            "contact", "demo-002", "--name", "Sam", "--email", "sam@example.com"
        ])

        self.assertEqual("Sam", args.name)
        self.assertEqual("sam@example.com", args.email)

    def test_update_deadline_validates_and_persists_date(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_deadline("demo-002", "2027-01-15")

        self.assertEqual("2027-01-15", updated.deadline)
        self.assertEqual("2027-01-15", self.agent.list_jobs()[0].deadline)
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.agent.update_deadline("demo-002", "next week")

    def test_update_follow_up_validates_and_persists_date(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_follow_up("demo-002", "2027-01-20")

        self.assertEqual("2027-01-20", updated.follow_up_date)
        self.assertEqual("2027-01-20", self.agent.list_jobs()[0].follow_up_date)
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.agent.update_follow_up("demo-002", "tomorrow")

    def test_update_application_date_validates_and_persists(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_application_date("demo-002", "2027-01-05")

        self.assertEqual("2027-01-05", updated.applied_date)
        self.assertEqual("2027-01-05", self.agent.list_jobs()[0].applied_date)
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.agent.update_application_date("demo-002", "last week")

    def test_applied_command_parses_date_and_clear(self) -> None:
        dated = build_parser().parse_args([
            "applied", "demo-002", "--date", "2027-01-05"
        ])
        cleared = build_parser().parse_args(["applied", "demo-002", "--clear"])

        self.assertEqual("2027-01-05", dated.date)
        self.assertTrue(cleared.clear)

    def test_update_interview_validates_and_persists_schedule(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_interview("demo-002", "2027-02-01", " Video ")

        self.assertEqual("2027-02-01", updated.interview_date)
        self.assertEqual("Video", self.agent.list_jobs()[0].interview_format)
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.agent.update_interview("demo-002", "Monday")

    def test_interview_command_parses_schedule(self) -> None:
        args = build_parser().parse_args([
            "interview", "demo-002", "--date", "2027-02-01", "--format", "video"
        ])

        self.assertEqual("2027-02-01", args.date)
        self.assertEqual("video", args.format)

    def test_update_salary_validates_and_persists(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_salary("demo-002", "  €70k-€85k  ")

        self.assertEqual("€70k-€85k", updated.salary_range)
        self.assertEqual("€70k-€85k", self.agent.list_jobs()[0].salary_range)
        with self.assertRaisesRegex(ValueError, "cannot be empty"):
            self.agent.update_salary("demo-002", "  ")

    def test_salary_command_parses_range(self) -> None:
        args = build_parser().parse_args([
            "salary", "demo-002", "--range", "€70k-€85k"
        ])

        self.assertEqual("€70k-€85k", args.range)

    def test_update_work_arrangement_validates_and_persists(self) -> None:
        self.agent.search_and_save("AI Engineer")

        updated = self.agent.update_work_arrangement("demo-002", " Hybrid ")

        self.assertEqual("hybrid", updated.work_arrangement)
        self.assertEqual("hybrid", self.agent.list_jobs()[0].work_arrangement)
        with self.assertRaisesRegex(ValueError, "remote, hybrid, or onsite"):
            self.agent.update_work_arrangement("demo-002", "flexible")

    def test_work_mode_command_parses_arrangement(self) -> None:
        args = build_parser().parse_args([
            "work-mode", "demo-002", "--value", "remote"
        ])

        self.assertEqual("remote", args.value)

    def test_follow_up_command_parses_date_and_clear(self) -> None:
        dated = build_parser().parse_args([
            "follow-up", "demo-002", "--date", "2027-01-20"
        ])
        cleared = build_parser().parse_args(["follow-up", "demo-002", "--clear"])

        self.assertEqual("2027-01-20", dated.date)
        self.assertTrue(cleared.clear)

    def test_add_tag_persists_without_duplicates(self) -> None:
        self.agent.search_and_save("AI Engineer")

        self.agent.add_tag("demo-002", "Python")
        updated = self.agent.add_tag("demo-002", "python")

        self.assertEqual(["Python"], updated.tags)
        self.assertEqual(["Python"], self.agent.list_jobs()[0].tags)

    def test_remove_tag_is_case_insensitive(self) -> None:
        self.agent.search_and_save("AI Engineer")
        self.agent.add_tag("demo-002", "Python")

        updated = self.agent.remove_tag("demo-002", "python")

        self.assertEqual([], updated.tags)
        self.assertEqual([], self.agent.list_jobs()[0].tags)

    def test_deadline_can_be_cleared(self) -> None:
        self.agent.search_and_save("AI Engineer")
        self.agent.update_deadline("demo-002", "2027-01-15")

        updated = self.agent.update_deadline("demo-002", "")

        self.assertEqual("", updated.deadline)

    def test_priority_command_parses_level(self) -> None:
        args = build_parser().parse_args([
            "priority", "demo-002", "--level", "high"
        ])

        self.assertEqual("demo-002", args.job_id)
        self.assertEqual("high", args.level)

    def test_score_command_parses_value(self) -> None:
        args = build_parser().parse_args(["score", "demo-002", "--value", "92"])

        self.assertEqual("demo-002", args.job_id)
        self.assertEqual(92, args.value)

    def test_deadline_command_parses_date(self) -> None:
        args = build_parser().parse_args([
            "deadline", "demo-002", "--date", "2027-01-15"
        ])

        self.assertEqual("demo-002", args.job_id)
        self.assertEqual("2027-01-15", args.date)

    def test_list_command_parses_company(self) -> None:
        args = build_parser().parse_args(["list", "--company", "Sample Systems"])

        self.assertEqual("Sample Systems", args.company)

    def test_list_command_parses_query(self) -> None:
        args = build_parser().parse_args(["list", "--query", "python remote"])

        self.assertEqual("python remote", args.query)

    def test_tag_commands_parse_values(self) -> None:
        add_args = build_parser().parse_args(["tag", "demo-002", "python"])
        remove_args = build_parser().parse_args(["untag", "demo-002", "python"])

        self.assertEqual(("demo-002", "python"), (add_args.job_id, add_args.tag))
        self.assertEqual("untag", remove_args.command)

    def test_list_can_sort_high_priority_first(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_priority("demo-003", JobPriority.HIGH)
        self.agent.update_priority("demo-001", JobPriority.LOW)

        jobs = self.agent.list_jobs(sort_priority=True)

        self.assertEqual(["demo-003", "demo-002", "demo-001"], [job.id for job in jobs])

    def test_list_can_sort_highest_match_score_first(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_match_score("demo-001", 70)
        self.agent.update_match_score("demo-003", 95)

        jobs = self.agent.list_jobs(sort_score=True)

        self.assertEqual(["demo-003", "demo-001", "demo-002"], [job.id for job in jobs])

    def test_list_can_filter_by_minimum_score(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_match_score("demo-001", 70)
        self.agent.update_match_score("demo-003", 95)

        jobs = self.agent.list_jobs(min_score=80)

        self.assertEqual(["demo-003"], [job.id for job in jobs])

    def test_list_can_sort_earliest_deadline_first(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_deadline("demo-001", "2027-02-01")
        self.agent.update_deadline("demo-003", "2027-01-15")

        jobs = self.agent.list_jobs(sort_deadline=True)

        self.assertEqual(["demo-003", "demo-001", "demo-002"], [job.id for job in jobs])

    def test_list_can_filter_upcoming_follow_ups(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_follow_up("demo-001", "2027-01-10")
        self.agent.update_follow_up("demo-002", "2027-02-10")

        jobs = self.agent.list_jobs(follow_up_before="2027-01-31")

        self.assertEqual(["demo-001"], [job.id for job in jobs])
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.agent.list_jobs(follow_up_before="soon")

    def test_list_can_filter_upcoming_interviews(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_interview("demo-001", "2027-02-01")
        self.agent.update_interview("demo-002", "2027-03-01")

        jobs = self.agent.list_jobs(interview_before="2027-02-15")

        self.assertEqual(["demo-001"], [job.id for job in jobs])
        with self.assertRaisesRegex(ValueError, "YYYY-MM-DD"):
            self.agent.list_jobs(interview_before="soon")

    def test_list_can_filter_by_company(self) -> None:
        self.agent.search_and_save("")

        jobs = self.agent.list_jobs(company="sample")

        self.assertEqual(["demo-002"], [job.id for job in jobs])

    def test_list_can_filter_by_source(self) -> None:
        self.agent.search_and_save("")

        jobs = self.agent.list_jobs(source="sample")

        self.assertEqual(["demo-002"], [job.id for job in jobs])

    def test_list_can_filter_by_tag(self) -> None:
        self.agent.search_and_save("")
        self.agent.add_tag("demo-001", "Remote")
        self.agent.add_tag("demo-003", "Frontend")

        jobs = self.agent.list_jobs(tag="remote")

        self.assertEqual(["demo-001"], [job.id for job in jobs])

    def test_list_can_filter_by_text_query(self) -> None:
        self.agent.search_and_save("")

        jobs = self.agent.list_jobs(query="practical agents")

        self.assertEqual(["demo-002"], [job.id for job in jobs])

    def test_overdue_jobs_uses_reference_date(self) -> None:
        self.agent.search_and_save("AI Engineer")
        self.agent.search_and_save("Frontend Developer")
        self.agent.update_deadline("demo-002", "2027-01-15")
        self.agent.update_deadline("demo-003", "2027-02-01")

        jobs = self.agent.overdue_jobs(date(2027, 1, 20))

        self.assertEqual(["demo-002"], [job.id for job in jobs])

    def test_job_can_be_marked_withdrawn(self) -> None:
        self.agent.search_and_save("Python Developer")

        updated = self.agent.update_job("demo-001", JobStatus.WITHDRAWN)

        self.assertEqual(JobStatus.WITHDRAWN, updated.status)

    def test_summary_counts_jobs_by_status(self) -> None:
        self.agent.search_and_save("AI Engineer")
        self.agent.update_job("demo-002", JobStatus.APPLIED)

        summary = self.agent.status_summary()

        self.assertEqual(1, summary["applied"])
        self.assertEqual(0, summary["saved"])

    def test_remove_deletes_tracked_job(self) -> None:
        self.agent.search_and_save("Python Developer")

        removed = self.agent.remove_job("demo-001")

        self.assertEqual("demo-001", removed.id)
        self.assertEqual([], self.agent.list_jobs())

    def test_export_writes_jobs_to_csv(self) -> None:
        self.agent.search_and_save("AI Engineer")
        self.agent.search_and_save("Frontend Developer")
        self.agent.update_job("demo-002", JobStatus.APPLIED)
        output = Path(self.temp_dir.name) / "jobs.csv"

        self.agent.export_csv(str(output), JobStatus.APPLIED)

        with output.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual("demo-002", rows[0]["id"])
        self.assertEqual("AI Engineer", rows[0]["title"])
        self.assertEqual(1, len(rows))

    def test_export_can_filter_by_company(self) -> None:
        self.agent.search_and_save("")
        output = Path(self.temp_dir.name) / "company-jobs.csv"

        self.agent.export_csv(str(output), company="Demo Studio")

        with output.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(["demo-003"], [row["id"] for row in rows])

    def test_export_can_filter_by_source(self) -> None:
        self.agent.search_and_save("")
        output = Path(self.temp_dir.name) / "source-jobs.csv"

        self.agent.export_csv(str(output), source="Example Careers")

        with output.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(["demo-001"], [row["id"] for row in rows])

    def test_export_filters_and_formats_tags(self) -> None:
        self.agent.search_and_save("")
        self.agent.add_tag("demo-001", "python")
        self.agent.add_tag("demo-001", "remote")
        output = Path(self.temp_dir.name) / "tagged-jobs.csv"

        self.agent.export_csv(str(output), tag="remote")

        with output.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual("python;remote", rows[0]["tags"])
        self.assertEqual(1, len(rows))

    def test_export_can_filter_by_minimum_score(self) -> None:
        self.agent.search_and_save("")
        self.agent.update_match_score("demo-002", 90)
        output = Path(self.temp_dir.name) / "matched-jobs.csv"

        self.agent.export_csv(str(output), min_score=80)

        with output.open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(["demo-002"], [row["id"] for row in rows])


if __name__ == "__main__":
    unittest.main()
