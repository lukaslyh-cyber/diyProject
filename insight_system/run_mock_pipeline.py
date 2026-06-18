from __future__ import annotations

import json
from pathlib import Path

from insight_system.pipeline import InsightPipeline


def main() -> None:
    data_path = Path(__file__).with_name("mock_articles.json")
    records = json.loads(data_path.read_text(encoding="utf-8"))
    result = InsightPipeline().refresh(records)
    print(json.dumps(result.__dict__, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
