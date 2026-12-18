from __future__ import annotations

import json
from pathlib import Path
from typing import Union

from .models import Job


class JsonJobStore:
    def __init__(self, path: Union[str, Path] = "data/jobs.json") -> None:
        self.path = Path(path)

    def load(self) -> list[Job]:
        if not self.path.exists():
            return []
        data = json.loads(self.path.read_text(encoding="utf-8"))
        return [Job.from_dict(item) for item in data]

    def save(self, jobs: list[Job]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = [job.to_dict() for job in jobs]
        self.path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
