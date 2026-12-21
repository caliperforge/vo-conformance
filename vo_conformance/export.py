import json
import os
import re
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAYS = 30


def build(root: Path, today: date) -> str:
    first = today - timedelta(days=DAYS - 1)
    rows = []
    newest = None
    for day in (first + timedelta(days=i) for i in range(DAYS)):
        path = root / "results" / f"{day}.jsonl"
        if not path.exists():
            continue
        newest = path
        for line in path.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                rows.append([str(day), r["client"], r["service"], r["behaviour"], r["outcome"], r.get("note")])
    if newest is None:
        raise ValueError(f"vo_conformance.json: no results since {first}")
    readme = (root / "README.md").read_text()
    descriptions = dict(re.findall(r"^Behaviour `([^`]+)`: (.+)$", readme, re.MULTILINE))
    behaviours = {}
    for b in dict.fromkeys(row[3] for row in rows):
        if b not in descriptions:
            raise ValueError(f"vo_conformance.json: no description for {b}")
        behaviours[b] = descriptions[b]
    run_at = subprocess.run(
        ["git", "log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%dT%H:%M:%SZ", "--", f"results/{newest.name}"],
        cwd=root,
        env={**os.environ, "TZ": "UTC"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    data = {
        "metric": "vo_conformance",
        "title": "VO conformance",
        "unit": "outcomes per client, service and behaviour per UTC day",
        "columns": ["day", "client", "service", "behaviour", "outcome", "note"],
        "rows": rows,
        "behaviours": behaviours,
        "run_at": run_at,
        "source": "https://github.com/caliperforge/vo-conformance/tree/main/results",
        "definition": "Every row of caliperforge/vo-conformance results/<day>.jsonl for the 30 UTC days to today,"
        " in file order: the day, the client, the service, the behaviour, its outcome (pass, fail, not supported"
        " or service down) and its note. behaviours holds the README description of each behaviour in the rows,"
        " and run_at the commit time of the newest results file.",
        "caveat": "A day the daily run committed no results file has no rows. Notes are as the runner wrote them,"
        " and null where it wrote none.",
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    out = ROOT / "export" / "vo_conformance.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(ROOT, datetime.now(UTC).date()))
