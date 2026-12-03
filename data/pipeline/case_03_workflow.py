#!/usr/bin/env python3
"""
Case 3 evidence processing workflow.

Supports:
- Exact archive-member selection
- Direct JSONL input
- ECS/Winlogbeat normalization
- Configurable host and UTC time window
- Process-parent context
- Deterministic evidence generation
- Curated-evidence comparison
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from case_03_normalize import normalize, redact, utc_datetime, utc_string
from case_03_selection import (
    case3_selection,
    clean_host,
    enrich_parent_context,
    in_scope,
)
from case_03_source import open_source, read_jsonl


DEFAULT_MEMBER = "host1_bestpractice/winlogbeat_01.jsonl"
DEFAULT_HOST = "CLIENT2"
DEFAULT_START = "2021-06-18T12:34:00Z"
DEFAULT_END = "2021-06-18T12:38:30Z"

TOOL_VERSION = "case3-workflow-v1"

PROCESS_NAMES = {
    "python.exe",
    "powershell.exe",
    "setdefaultbrowser.exe",
    "firefox.exe",
}

OFFLINEJOIN_TARGET_PREFIXES = (
    r"HKLM\System\CurrentControlSet\Control\Lsa\OfflineJoin",
    r"HKLM\System\CurrentControlSet\Services\Netlogon",
)


def evidence_output(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    evidence = []

    for index, record in enumerate(records, start=1):
        flat = {
            key: value
            for key, value in record.items()
            if not key.startswith("_")
        }
        flat = redact(flat)
        flat["EvidenceID"] = f"E{index:03d}"
        flat["EventTime"] = flat["@timestamp"]
        flat["SourceLineNumber"] = record["_source_line"]
        flat["SourceEvent"] = record["_raw"]
        evidence.append(flat)

    return evidence


def process(
    input_path: Path,
    member: str,
    host: str,
    start_text: str,
    end_text: str,
    config: dict[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    start = utc_datetime(start_text)
    end = utc_datetime(end_text)
    if end <= start:
        raise ValueError("End time must be later than start time")

    source_label, binary_stream, member_hash, archive_hash = open_source(
        input_path,
        member,
    )
    with binary_stream:
        records, parse_summary = read_jsonl(binary_stream, source_label)

    normalized = [normalize(record) for record in records]
    normalized.sort(
        key=lambda record: (
            record["_timestamp_dt"] or datetime.max.replace(
                tzinfo=timezone.utc
            ),
            record["_source_line"],
        )
    )

    all_scope_records = [
        record for record in normalized
        if in_scope(record, host, start, end)
    ]
    host_match_count = sum(
        1 for record in normalized
        if record["Hostname"]
        and clean_host(record["Hostname"]) == clean_host(host)
    )
    time_match_count = sum(
        1 for record in normalized
        if record["_timestamp_dt"]
        and start <= record["_timestamp_dt"] < end
    )
    selected = [
        record for record in all_scope_records
        if case3_selection(record, config)
    ]
    selected = enrich_parent_context(selected, normalized)
    evidence = evidence_output(selected)

    metadata = {
        "tool": "COS40005 Case 3 Processing Workflow",
        "tool_version": TOOL_VERSION,
        "source": {
            "input": str(input_path),
            "archive_member": member if archive_hash else None,
            "direct_file": source_label if not archive_hash else None,
            "archive_sha256": archive_hash,
            "member_sha256": member_hash,
        },
        "selection": {
            "host": host,
            "start": utc_string(start),
            "end": utc_string(end),
            "interval": "[start,end)",
            "process_names": sorted(
                str(item)
                for item in config.get("process_names", [])
            ),
        },
        "counts": {
            **parse_summary,
            "normalized_records": len(normalized),
            "host_matched_records": host_match_count,
            "time_matched_records": time_match_count,
            "host_and_time_matched_records": len(all_scope_records),
            "selected_records": len(selected),
        },
    }
    return metadata, evidence


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {
            "process_names": sorted(PROCESS_NAMES),
            "registry_target_prefixes": list(
                OFFLINEJOIN_TARGET_PREFIXES
            ),
        }

    config = json.loads(path.read_text(encoding="utf-8"))
    config.setdefault("process_names", sorted(PROCESS_NAMES))
    config.setdefault(
        "registry_target_prefixes",
        list(OFFLINEJOIN_TARGET_PREFIXES),
    )
    return config


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Process the SOCBED Case 3 evidence workflow"
    )
    parser.add_argument("--input", required=True)
    parser.add_argument("--member", default=DEFAULT_MEMBER)
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--start", default=DEFAULT_START)
    parser.add_argument("--end", default=DEFAULT_END)
    parser.add_argument("--config")
    parser.add_argument(
        "--output",
        default="data/scenarios/case_03/case_03_evidence.json",
    )
    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    if not input_path.exists():
        print(f"[ERROR] Input not found: {input_path}", file=sys.stderr)
        return 2

    try:
        config = load_config(
            Path(args.config).resolve() if args.config else None
        )
        metadata, evidence = process(
            input_path=input_path,
            member=args.member,
            host=args.host,
            start_text=args.start,
            end_text=args.end,
            config=config,
        )
    except (OSError, ValueError, json.JSONDecodeError, zipfile.BadZipFile) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    write_json(output_path, {"metadata": metadata, "events": evidence})
    print(
        "[case_03] "
        f"{metadata['counts']['selected_records']} selected events "
        f"→ {output_path}"
    )
    print(
        "[case_03] "
        f"{metadata['counts']['invalid_records']} malformed JSONL record(s)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())