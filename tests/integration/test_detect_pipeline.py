"""Pruebas de integración del pipeline de detección determinista."""

from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from threat_triage.adapters.parsers.nginx import NginxParser
from threat_triage.adapters.rules import load_rules
from threat_triage.application.detect import DetectService
from threat_triage.application.ingest import IngestService
from threat_triage.domain.detectors.signature import SignatureDetector
from threat_triage.interfaces.cli import app

ROOT = Path(__file__).resolve().parents[2]
ACCESS_LOG = ROOT / "data" / "synthetic" / "access.log"
RULES = ROOT / "rules" / "signatures.yaml"
EXPECTED_RULES = {"SQLI-001", "XSS-001", "TRAV-001", "SCAN-001", "BRUTE-002"}


def test_detect_pipeline_finds_exactly_the_expected_findings() -> None:
    parser = NginxParser()
    events = IngestService(parser).read_logs(ACCESS_LOG)

    assert len(events) == 20

    detector = SignatureDetector(load_rules(RULES))
    findings = DetectService(detector).detect(events)

    assert len(findings) == 5
    assert {finding.rule_id for finding in findings} == EXPECTED_RULES
    assert len({finding.id for finding in findings}) == 5
    assert all(finding.matcher == "aho_corasick" for finding in findings)
    assert all(finding.evidence for finding in findings)
    assert all(finding.decision.value == "pending" for finding in findings)


def test_scan_command_writes_json_report(tmp_path: Path) -> None:
    output = tmp_path / "report.json"

    result = CliRunner().invoke(
        app,
        [
            "scan",
            "--input",
            str(ACCESS_LOG),
            "--rules",
            str(RULES),
            "--output",
            str(output),
        ],
    )

    assert result.exit_code == 0, result.output
    assert "20 eventos procesados, 5 hallazgos encontrados." in result.output

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert len(payload) == 5
    assert {item["rule_id"] for item in payload} == EXPECTED_RULES
    assert {item["matcher"] for item in payload} == {"aho_corasick"}
    assert {item["severity_base"] for item in payload} == {
        "critical",
        "high",
        "medium",
    }
