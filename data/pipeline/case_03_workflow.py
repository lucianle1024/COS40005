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
import hashlib
import json
import re
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator
import io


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


def utc_datetime(value: str) -> datetime:
    if not value:
        raise ValueError("Missing timestamp")

    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)

    return parsed.astimezone(timezone.utc)


def utc_string(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(
        timespec="milliseconds"
    ).replace("+00:00", "Z")


def first(mapping: dict[str, Any], *paths: str) -> Any:
    """Read the first available dotted ECS path."""
    for path in paths:
        value: Any = mapping
        for component in path.split("."):
            if not isinstance(value, dict):
                value = None
                break
            value = value.get(component)

        if value is not None:
            return value
    return None


def clean_host(value: Any) -> str | None:
    if value is None:
        return None
    return str(value).strip().split(".")[0].upper()


def clean_id(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def event_id(raw: dict[str, Any]) -> int | None:
    value = first(raw, "winlog.event_id", "event.code")

    if value is None:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def process_name(process_executable: Any) -> str | None:
    if not process_executable:
        return None
    return str(process_executable).replace("\\", "/").rsplit("/", 1)[-1]


def redact_text(value: str) -> str:
    value = re.sub(
        r"(ConvertTo-SecureString\s+)(['\"])([^'\"]+)\2",
        r"\1\2[REDACTED]\2",
        value,
        flags=re.IGNORECASE,
    )
    value = re.sub(
        r"(DefaultPassword['\"]?\s*[-:]\s*(?:value|value=)?"
        r"\s*['\"]?)([^'\"\s;]+)",
        r"\1[REDACTED]",
        value,
        flags=re.IGNORECASE,
    )
    value = re.sub(
        r"(Set-ItemProperty[^\n]*?DefaultPassword[^\n]*?"
        r"(?:-Value|Value=)\s*['\"])([^'\"]+)(['\"])",
        r"\1[REDACTED]\3",
        value,
        flags=re.IGNORECASE,
    )
    return value


def redact(value: Any) -> Any:
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, dict):
        return {str(key): redact(item) for key, item in value.items()}
    return value


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(
    binary_stream: io.BufferedIOBase,
    source_name: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    text_stream = io.TextIOWrapper(binary_stream, encoding="utf-8")

    records: list[dict[str, Any]] = []
    invalid_lines: list[dict[str, Any]] = []
    valid_records = 0
    total_lines = 0

    for line_number, line in enumerate(text_stream, start=1):
        total_lines += 1

        if not line.strip():
            continue

        try:
            raw = json.loads(line)
            if not isinstance(raw, dict):
                raise ValueError("JSON value is not an object")
        except json.JSONDecodeError as exc:
            invalid_lines.append({
                "source": source_name,
                "line": line_number,
                "error": exc.msg,
            })
            continue
        except ValueError as exc:
            invalid_lines.append({
                "source": source_name,
                "line": line_number,
                "error": str(exc),
            })
            continue

        raw["_source_line_number"] = line_number
        records.append(raw)
        valid_records += 1

    summary = {
        "total_lines": total_lines,
        "valid_records": valid_records,
        "invalid_records": len(invalid_lines),
        "invalid_line_details": invalid_lines,
    }
    return records, summary


def open_source(
    input_path: Path,
    member: str,
) -> tuple[str, Iterator[bytes], str, str | None]:
    """
    Return source label, a line-byte iterator, member hash and archive hash.
    """
    if input_path.is_dir():
        raise ValueError(f"Input is a directory, not a file: {input_path}")

    if input_path.suffix.lower() == ".jsonl":
        return (
            input_path.name,
            input_path.open("rb"),
            sha256_file(input_path),
            None,
        )

    if input_path.suffix.lower() not in (".zip",):
        raise ValueError(
            f"Unsupported input extension: {input_path.suffix}; "
            "use .zip or .jsonl"
        )

    archive_hash = sha256_file(input_path)

    with zipfile.ZipFile(input_path, "r") as archive:
        candidates = [
            name for name in archive.namelist()
            if name == member
        ]

        if not candidates:
            raise ValueError(
                f"Expected archive member not found: {member}"
            )
        if len(candidates) != 1:
            raise ValueError(
                f"Archive member is ambiguous: {member}"
            )

        info = archive.getinfo(member)
        if info.is_dir():
            raise ValueError(f"Expected JSONL member is a directory: {member}")

        data = archive.read(info)
        stream = io.BytesIO(data)
        member_hash = sha256_bytes(data)

    return member, iter(stream), member_hash, archive_hash


def normalize(raw: dict[str, Any]) -> dict[str, Any]:
    timestamp = first(raw, "@timestamp", "event.created")
    try:
        timestamp_dt = utc_datetime(str(timestamp)) if timestamp else None
    except (TypeError, ValueError):
        timestamp_dt = None

    source_host = first(raw, "host.name", "winlog.computer_name")
    hostname = clean_host(source_host)

    eid = event_id(raw)

    user = first(
        raw,
        "user.name",
        "winlog.event_data.User",
        "winlog.event_data.TargetUserName",
    )

    process = raw.get("process") if isinstance(raw.get("process"), dict) else {}
    parent = process.get("parent") if isinstance(process.get("parent"), dict) else {}

    process_entity = first(
        raw,
        "process.entity_id",
        "winlog.event_data.ProcessGuid",
    )
    parent_entity = first(
        raw,
        "process.parent.entity_id",
        "winlog.event_data.ParentProcessGuid",
    )

    process_pid = first(
        raw,
        "process.pid",
        "winlog.event_data.ProcessId",
    )
    parent_pid = first(
        raw,
        "process.parent.pid",
        "winlog.event_data.ParentProcessId",
    )

    executable = first(
        raw,
        "process.executable",
        "winlog.event_data.Image",
    )
    process_name_value = first(
        raw,
        "process.name",
        "winlog.event_data.ProcessName",
    )

    if not process_name_value and executable:
        process_name_value = process_name(executable)

    command_line = first(
        raw,
        "process.command_line",
        "winlog.event_data.CommandLine",
        "winlog.event_data.HostApplication",
    )

    provider = first(
        raw,
        "winlog.provider_name",
        "event.provider",
    )
    channel = first(
        raw,
        "winlog.channel",
        "event.module",
    )

    image = first(raw, "winlog.event_data.Image", "process.executable")
    parent_image = first(
        raw,
        "winlog.event_data.ParentImage",
        "process.parent.executable",
    )
    parent_command = first(
        raw,
        "winlog.event_data.ParentCommandLine",
        "process.parent.command_line",
    )

    hashes = {}
    md5 = first(raw, "winlog.event_data.Hashes.md5")
    sha256 = first(raw, "winlog.event_data.Hashes.sha256")

    if not md5:
        hash_text = first(raw, "winlog.event_data.Hashes")
        if isinstance(hash_text, str):
            match = re.search(r"\bMD5=([0-9A-Fa-f]+)", hash_text)
            if match:
                md5 = match.group(1)
            match = re.search(r"\bSHA256=([0-9A-Fa-f]+)", hash_text)
            if match:
                sha256 = match.group(1)

    if md5:
        hashes["md5"] = md5
    if sha256:
        hashes["sha256"] = sha256

    event_data = first(raw, "winlog.event_data")
    if not isinstance(event_data, dict):
        event_data = {}

    normalized = {
        "@timestamp": utc_string(timestamp_dt) if timestamp_dt else None,
        "_timestamp_dt": timestamp_dt,
        "EventID": eid,
        "SourceName": provider,
        "Channel": channel,
        "Hostname": hostname,
        "User": user,
        "ProcessId": clean_id(process_pid),
        "Image": image,
        "ProcessName": process_name_value,
        "CommandLine": command_line,
        "ProcessGuid": clean_id(process_entity),
        "ParentProcessId": clean_id(parent_pid),
        "ParentImage": parent_image,
        "ParentProcessName": (
            process_name(parent_image) if parent_image else None
        ),
        "ParentCommandLine": parent_command,
        "ParentProcessGuid": clean_id(parent_entity),
        "_source_line": raw["_source_line_number"],
        "_raw": redact(raw),
    }

    if hashes:
        normalized["Hashes"] = hashes

    if eid == 4103:
        normalized["PowerShellCommandDetail"] = first(
            raw,
            "message",
            "winlog.event_data.Message",
            "winlog.event_data.Payload",
        )

    if eid == 4104:
        script = first(
            raw,
            "winlog.event_data.ScriptBlockText",
            "winlog.event_data.ScriptBlock",
            "winlog.event_data.Message",
            "message",
        )
        normalized["PowerShellScriptBlock"] = script

    if eid in (3, 4648):
        normalized.update({
            "SourceAddress": first(
                raw,
                "source.ip",
                "winlog.event_data.SourceIp",
            ),
            "SourcePort": first(
                raw,
                "source.port",
                "winlog.event_data.SourcePort",
            ),
            "DestinationAddress": first(
                raw,
                "destination.ip",
                "winlog.event_data.DestinationIp",
            ),
            "DestinationPort": first(
                raw,
                "destination.port",
                "winlog.event_data.DestinationPort",
            ),
            "Protocol": first(
                raw,
                "network.transport",
                "winlog.event_data.Protocol",
            ),
        })

    if eid == 13:
        normalized.update({
            "TargetObject": first(
                raw,
                "winlog.event_data.TargetObject",
                "registry.path",
            ),
            "Details": first(
                raw,
                "winlog.event_data.Details",
            ),
        })

    if eid == 4648:
        normalized.update({
            "CredentialAccount": first(
                raw,
                "winlog.event_data.SubjectUserName",
                "winlog.event_data.TargetUserName",
            ),
            "CredentialDomain": first(
                raw,
                "winlog.event_data.SubjectDomainName",
                "winlog.event_data.TargetDomainName",
            ),
            "TargetServer": first(
                raw,
                "winlog.event_data.TargetServerName",
            ),
            "TargetService": first(
                raw,
                "winlog.event_data.TargetInfo",
            ),
            "NetworkAddress": first(
                raw,
                "winlog.event_data.IpAddress",
            ),
            "NetworkPort": first(
                raw,
                "winlog.event_data.IpPort",
            ),
        })

    return normalized


def in_scope(
    record: dict[str, Any],
    host: str,
    start: datetime,
    end: datetime,
) -> bool:
    timestamp = record["_timestamp_dt"]

    if timestamp is None:
        return False
    if record["Hostname"] and clean_host(record["Hostname"]) != clean_host(host):
        return False
    return start <= timestamp < end  # Half-open UTC interval


def case3_selection(record: dict[str, Any], config: dict[str, Any]) -> bool:
    """
    Preserve the manually curated 23-event classes while not relying on
    attack-only Sigma detections.

    The classes are evidence classes, not conclusions about maliciousness.
    """
    eid = record["EventID"]

    if eid == 1:
        name = str(record["ProcessName"] or "").lower()
        configured = {
            str(item).lower()
            for item in config.get("process_names", [])
        }
        return name in configured

    if eid in (4103, 4104):
        return True

    if eid == 13:
        target = str(record.get("TargetObject") or "")
        prefixes = tuple(config.get("registry_target_prefixes", []))
        return any(target.startswith(prefix) for prefix in prefixes)

    if eid == 3:
        return True

    if eid == 4648:
        return True

    return False


def enrich_parent_context(
    selected: list[dict[str, Any]],
    all_records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    entity_index: dict[tuple[str, str], dict[str, Any]] = {}

    for record in all_records:
        host = clean_host(record["Hostname"])
        entity = record["ProcessGuid"]

        if host and entity:
            entity_index[(host, entity)] = record

    enriched = []

    for record in selected:
        host = clean_host(record["Hostname"])
        parent_entity = record["ParentProcessGuid"]

        if host and parent_entity:
            parent = entity_index.get((host, parent_entity))

            if parent:
                record["ParentImage"] = (
                    record["ParentImage"] or parent["Image"]
                )
                record["ParentProcessName"] = (
                    record["ParentProcessName"]
                    or parent["ProcessName"]
                )
                record["ParentCommandLine"] = (
                    record["ParentCommandLine"]
                    or parent["CommandLine"]
                )
                record["ParentContextStatus"] = "found"
            else:
                record["ParentContextStatus"] = "unresolved"

        enriched.append(record)

    return enriched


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

        # Stable traceable raw event.
        flat["SourceEvent"] = record["_raw"]

        evidence.append(flat)

    return evidence


def archive_jsonl_iterator(stream: io.BytesIO) -> Iterator[bytes]:
    for line in stream:
        yield line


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

    if hasattr(binary_stream, "read"):
        records, parse_summary = read_jsonl(binary_stream, source_label)
    else:
        raise ValueError("Source did not provide a binary stream")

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


def compare_reference(
    reference_path: Path,
    evidence: list[dict[str, Any]],
) -> dict[str, Any]:
    reference: list[dict[str, Any]] = []

    # The curated Case 3 evidence file is JSON Lines: one JSON object per line.
    with reference_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue

            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise json.JSONDecodeError(
                    f"Invalid curated reference JSON at line {line_number}: {exc.msg}",
                    exc.doc,
                    exc.pos,
                )

            if not isinstance(event, dict):
                raise ValueError(
                    f"Curated reference line {line_number} is not a JSON object"
                )

            reference.append(event)

    def reference_key(event: dict[str, Any]) -> tuple[Any, ...]:
        return (
            event.get("@timestamp"),
            event.get("EventID"),
            clean_host(event.get("Hostname")),
            event.get("SourceLineNumber"),
        )

    def evidence_key(event: dict[str, Any]) -> tuple[Any, ...]:
        return (
            event.get("@timestamp"),
            event.get("EventID"),
            clean_host(event.get("Hostname")),
            event.get("SourceLineNumber"),
        )

    reference_by_key = {
        reference_key(event): event
        for event in reference
    }
    evidence_by_key = {
        evidence_key(event): event
        for event in evidence
    }

    missing = [
        event
        for key, event in reference_by_key.items()
        if key not in evidence_by_key
    ]
    extra = [
        event
        for key, event in evidence_by_key.items()
        if key not in reference_by_key
    ]

    return {
        "reference_event_count": len(reference),
        "generated_event_count": len(evidence),
        "missing_reference_events": [
            {
                "EvidenceID": event.get("EvidenceID"),
                "timestamp": event.get("@timestamp"),
                "EventID": event.get("EventID"),
                "SourceLineNumber": event.get("SourceLineNumber"),
            }
            for event in missing
        ],
        "extra_generated_events": [
            {
                "timestamp": event.get("@timestamp"),
                "EventID": event.get("EventID"),
                "SourceLineNumber": event.get("SourceLineNumber"),
            }
            for event in extra
        ],
    }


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
        default="data/scenarios/case_03/generated/"
                "case_03_evidence.generated.json",
    )
    parser.add_argument("--reference")
    parser.add_argument(
        "--comparison-output",
        default="data/scenarios/case_03/generated/"
                "case_03_comparison.json",
    )
    args = parser.parse_parser_args() if False else parser.parse_args()

    input_path = Path(args.input).resolve()
    output_path = Path(args.output).resolve()
    reference_path = (
        Path(args.reference).resolve()
        if args.reference
        else None
    )
    comparison_path = (
        Path(args.comparison_output).resolve()
    )

    if not input_path.exists():
        print(f"[ERROR] Input not found: {input_path}", file=sys.stderr)
        return 2

    if output_path.resolve() == (
        Path("data/scenarios/case_03/case_03_evidence.json").resolve()
    ):
        print(
            "[ERROR] Refusing to overwrite the curated reference.",
            file=sys.stderr,
        )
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

    output_document = {
        "metadata": metadata,
        "events": evidence,
    }

    write_json(output_path, output_document)

    print(
        "[case_03] "
        f"{metadata['counts']['selected_records']} selected events "
        f"→ {output_path}"
    )
    print(
        "[case_03] "
        f"{metadata['counts']['invalid_records']} malformed JSONL record(s)"
    )

    if reference_path:
        if not reference_path.exists():
            print(
                f"[ERROR] Reference not found: {reference_path}",
                file=sys.stderr,
            )
            return 2

        try:
            report = compare_reference(reference_path, evidence)
            write_json(comparison_path, report)

            print(
                "[case_03] Comparison: "
                f"{len(report['missing_reference_events'])} missing, "
                f"{len(report['extra_generated_events'])} extra "
                f"→ {comparison_path}"
            )
        except (OSError, json.JSONDecodeError) as exc:
            print(
                f"[ERROR] Comparison failed: {exc}",
                file=sys.stderr,
            )
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())