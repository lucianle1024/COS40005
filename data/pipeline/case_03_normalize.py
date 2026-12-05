"""Timestamp, redaction, and ECS/Winlogbeat event normalization."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any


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


def normalize(raw: dict[str, Any]) -> dict[str, Any]:
    timestamp = first(raw, "@timestamp", "event.created")
    try:
        timestamp_dt = utc_datetime(str(timestamp)) if timestamp else None
    except (TypeError, ValueError):
        timestamp_dt = None

    hostname = clean_host(first(raw, "host.name", "winlog.computer_name"))
    eid = event_id(raw)
    user = first(
        raw,
        "user.name",
        "winlog.event_data.User",
        "winlog.event_data.TargetUserName",
    )
    process_entity = first(raw, "process.entity_id", "winlog.event_data.ProcessGuid")
    parent_entity = first(
        raw,
        "process.parent.entity_id",
        "winlog.event_data.ParentProcessGuid",
    )
    process_pid = first(raw, "process.pid", "winlog.event_data.ProcessId")
    parent_pid = first(
        raw,
        "process.parent.pid",
        "winlog.event_data.ParentProcessId",
    )
    executable = first(raw, "process.executable", "winlog.event_data.Image")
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
    provider = first(raw, "winlog.provider_name", "event.provider")
    channel = first(raw, "winlog.channel", "event.module")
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

    hashes: dict[str, Any] = {}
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
        "ParentProcessName": process_name(parent_image) if parent_image else None,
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
        normalized["PowerShellScriptBlock"] = first(
            raw,
            "winlog.event_data.ScriptBlockText",
            "winlog.event_data.ScriptBlock",
            "winlog.event_data.Message",
            "message",
        )
    if eid in (3, 4648):
        normalized.update({
            "SourceAddress": first(raw, "source.ip", "winlog.event_data.SourceIp"),
            "SourcePort": first(raw, "source.port", "winlog.event_data.SourcePort"),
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
            "Details": first(raw, "winlog.event_data.Details"),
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
            "TargetServer": first(raw, "winlog.event_data.TargetServerName"),
            "TargetService": first(raw, "winlog.event_data.TargetInfo"),
            "NetworkAddress": first(raw, "winlog.event_data.IpAddress"),
            "NetworkPort": first(raw, "winlog.event_data.IpPort"),
        })

    return normalized