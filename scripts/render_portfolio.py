"""Render a standalone, offline report from the committed evidence manifest."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
portfolio = ROOT / "portfolio"
artifact = json.loads((portfolio / "artifact.json").read_text(encoding="utf-8"))
payload = json.dumps(artifact, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
template = (portfolio / "report-template.html").read_text(encoding="utf-8")
assert template.count("__REPORT_DATA__") == 1
(portfolio / "report.html").write_text(template.replace("__REPORT_DATA__", payload), encoding="utf-8")
print("Wrote portfolio/report.html")
