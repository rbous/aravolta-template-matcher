from __future__ import annotations

import json
from pathlib import Path

from template_matcher import match_templates


HERE = Path(__file__).resolve().parent
DATA = HERE / "data"


def main() -> None:
    templates = json.loads((DATA / "templates.json").read_text(encoding="utf-8"))
    devices = json.loads((DATA / "discovered_devices.json").read_text(encoding="utf-8"))

    results = match_templates(templates=templates, devices=devices, review_threshold=0.70)
    for row in results:
        status = "OK" if not row["needs_review"] else "REVIEW"
        device_id = row["device_id"].ljust(10)
        vendor = row["vendor"].ljust(12)
        model = row["model"].ljust(18)
        template_id = row["matched_template_id"]
        score = f"{row['confidence']:.2f}"
        print(f"{status} {device_id} vendor={vendor} model={model} template={template_id} ({score})")


if __name__ == "__main__":
    main()

