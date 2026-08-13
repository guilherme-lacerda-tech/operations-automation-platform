from __future__ import annotations

import json
from pathlib import Path

from .mock_api import SyntheticOperationsApi
from .rules import evaluate


def run(devices_path: Path, output_path: Path) -> tuple[int, int]:
    api = SyntheticOperationsApi.from_file(devices_path)
    events = api.fetch_events()
    matches = [match for event in events for match in evaluate(event)]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        "\n".join(json.dumps(event.to_dict(), ensure_ascii=False) for event in events) + "\n",
        encoding="utf-8",
    )
    return len(events), len(matches)
