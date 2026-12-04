"""Scope filtering, Case 3 event selection, and process context enrichment."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from case_03_normalize import clean_host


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
    return start <= timestamp < end


def case3_selection(record: dict[str, Any], config: dict[str, Any]) -> bool:
    """Apply configured evidence classes, not attack-only detections."""
    eid = record["EventID"]

    if eid == 1:
        name = str(record["ProcessName"] or "").lower()
        configured = {
            str(item).lower()
            for item in config.get("process_names", [])
        }
        return name in configured
    if eid in (4103, 4104, 3, 4648):
        return True
    if eid == 13:
        target = str(record.get("TargetObject") or "")
        prefixes = tuple(config.get("registry_target_prefixes", []))
        return any(target.startswith(prefix) for prefix in prefixes)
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
                record["ParentImage"] = record["ParentImage"] or parent["Image"]
                record["ParentProcessName"] = (
                    record["ParentProcessName"] or parent["ProcessName"]
                )
                record["ParentCommandLine"] = (
                    record["ParentCommandLine"] or parent["CommandLine"]
                )
                record["ParentContextStatus"] = "found"
            else:
                record["ParentContextStatus"] = "unresolved"
        enriched.append(record)
    return enriched