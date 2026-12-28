# Job Search Agent Template

A small, dependency-free Python starter for building a job search and tracking agent.

The template already supports:

- searching a demo job provider with keyword and location filters;
- saving results to a local JSON store;
- deduplicating jobs by ID;
- listing tracked jobs by status;
- updating application status and notes;
- assigning and sorting jobs by priority;
- tracking, sorting, and reviewing application deadlines;
- filtering tracked jobs and exports by company;
- tagging jobs and filtering listings or exports by tag;
- searching tracked jobs across their text fields;
- scoring job matches and filtering by minimum score;
- tracking and filtering jobs by posting source;
- saving recruiter names and email addresses;
- scheduling follow-ups for applications;
- recording when applications were submitted;
- scheduling interviews with their format;
- recording compensation ranges;
- tracking remote, hybrid, or onsite arrangements;
- removing jobs that are no longer relevant;
- exporting tracked jobs to CSV;
- swapping in a real job-board API through a provider interface.

## Requirements

- Python 3.9+

## Quick start

```bash
python -m job_agent search --query "python developer" --location Remote --limit 5
python -m job_agent list
python -m job_agent update demo-001 --status applied --notes "Applied on company site"
python -m job_agent priority demo-001 --level high
python -m job_agent list --sort-priority
python -m job_agent score demo-001 --value 90
python -m job_agent source demo-001 --name LinkedIn
python -m job_agent contact demo-001 --name "Sam Recruiter" --email sam@example.com
python -m job_agent follow-up demo-001 --date 2027-01-20
python -m job_agent applied demo-001 --date 2027-01-05
python -m job_agent interview demo-001 --date 2027-02-01 --format video
python -m job_agent salary demo-001 --range "€70k-€85k"
python -m job_agent work-mode demo-001 --value remote
python -m job_agent list --interview-before 2027-02-15
python -m job_agent list --follow-up-before 2027-01-31
python -m job_agent list --sort-score
python -m job_agent list --min-score 80
python -m job_agent deadline demo-001 --date 2027-01-15
python -m job_agent list --sort-deadline
python -m job_agent overdue
python -m job_agent deadline demo-001 --clear
python -m job_agent list --status applied
python -m job_agent list --company "Example Labs"
python -m job_agent tag demo-001 python
python -m job_agent list --tag python
python -m job_agent list --query "python remote"
python -m job_agent untag demo-001 python
python -m job_agent summary
python -m job_agent update demo-001 --status withdrawn
python -m job_agent remove demo-001
python -m job_agent export --output jobs.csv
python -m job_agent export --status applied --output applied-jobs.csv
python -m job_agent export --company "Example Labs" --output example-jobs.csv
python -m job_agent export --tag python --output python-jobs.csv
python -m job_agent export --min-score 80 --output strong-matches.csv
python -m job_agent export --source LinkedIn --output linkedin-jobs.csv
```

Priorities default to `medium` and can be changed to `low`, `medium`, or `high`.
CSV exports include the priority column.
Deadlines use `YYYY-MM-DD` format and are also included in CSV exports.
Tags are matched case-insensitively and exported as semicolon-separated values.
Tracked-job searches match every query word across titles, companies, locations,
descriptions, notes, and tags.
Match scores range from 0 to 100 and are included in CSV exports.

Data is written to `data/jobs.json`. That file is ignored by Git.

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Project layout

```text
job_agent/
  __main__.py       CLI entry point
  agent.py          search and tracking orchestration
  models.py         job and status models
  providers.py      provider interface and demo provider
  storage.py        JSON persistence
tests/              unit tests
data/               local runtime data
```

## Add a real job provider

Implement the `JobProvider` protocol in `job_agent/providers.py`:

```python
class MyJobProvider:
    def search(self, query: str, location: str | None = None) -> list[Job]:
        # Call an API, normalize its response, and return Job objects.
        ...
```

Then replace `DemoJobProvider()` in `job_agent/__main__.py`. Keep API keys in environment variables or a local `.env` file; never commit them.

## Suggested next steps

1. Connect a job API or approved scraper.
2. Add ranking based on skills, salary, and preferences.
3. Add an LLM adapter for summaries and personalized match explanations.
4. Add notifications and a scheduler.
5. Replace JSON storage with SQLite or PostgreSQL when needed.
