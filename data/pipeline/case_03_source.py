"""Input handling for the Case 3 evidence workflow."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile
from pathlib import Path
from typing import Any, BinaryIO


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(
    binary_stream: BinaryIO,
    source_name: str,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    records: list[dict[str, Any]] = []
    invalid_lines: list[dict[str, Any]] = []
    total_lines = 0

    for line_number, raw_line in enumerate(binary_stream, start=1):
        total_lines += 1
        line = raw_line.decode("utf-8")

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

    summary = {
        "total_lines": total_lines,
        "valid_records": len(records),
        "invalid_records": len(invalid_lines),
        "invalid_line_details": invalid_lines,
    }
    return records, summary


def open_source(
    input_path: Path,
    member: str,
) -> tuple[str, BinaryIO, str, str | None]:
    """Return source label, readable stream, content hash, and archive hash."""
    if input_path.is_dir():
        raise ValueError(f"Input is a directory, not a file: {input_path}")

    if input_path.suffix.lower() == ".jsonl":
        return (
            input_path.name,
            input_path.open("rb"),
            sha256_file(input_path),
            None,
        )

    if input_path.suffix.lower() != ".zip":
        raise ValueError(
            f"Unsupported input extension: {input_path.suffix}; "
            "use .zip or .jsonl"
        )

    archive_hash = sha256_file(input_path)

    with zipfile.ZipFile(input_path, "r") as archive:
        candidates = [name for name in archive.namelist() if name == member]

        if not candidates:
            raise ValueError(f"Expected archive member not found: {member}")
        if len(candidates) != 1:
            raise ValueError(f"Archive member is ambiguous: {member}")

        info = archive.getinfo(member)
        if info.is_dir():
            raise ValueError(f"Expected JSONL member is a directory: {member}")

        data = archive.read(info)

    return member, io.BytesIO(data), sha256_bytes(data), archive_hash