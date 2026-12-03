"""SCRUM-60 draft: offline synthetic analysis; never infer scores from free text."""
import argparse
import csv
import json
import math
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import mean, median, stdev

METRICS = ("precision", "recall", "f1", "duration_seconds", "first_triage_seconds",
           "ai_runtime_seconds")
STRATUM = ("scenario_id", "scenario_version", "reference_sha256", "rubric_version")
GROUP = (*STRATUM, "condition", "model", "prompt_version")


def score_rows(data):
    if not isinstance(data, dict) or data.get("synthetic_only") is not True:
        raise ValueError("Draft analysis accepts synthetic data only")
    rows = data.get("scores")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected a nonempty scores list")
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid score row")
        for key in ("session_id", *STRATUM, "condition"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError(f"Missing {key}")
        if not re.fullmatch(r"[0-9a-f]{64}", row["reference_sha256"]):
            raise ValueError("Invalid reference hash")
        condition = row["condition"]
        if condition not in {"A", "B", "C"}:
            raise ValueError("Invalid condition")
        if row["session_id"] in seen:
            raise ValueError("Duplicate session or run ID")
        seen.add(row["session_id"])
        for metric in METRICS:
            value = row.get(metric)
            if value is None:
                continue
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError(f"Invalid {metric}")
            if metric in METRICS[:3] and value > 1:
                raise ValueError(f"Invalid {metric}")
        for key in ("model", "prompt_version"):
            if row.get(key) is not None and not isinstance(row[key], str):
                raise ValueError(f"Invalid {key}")
        if condition == "B":
            if any(not isinstance(row.get(k), str) or not row[k].strip()
                   for k in ("model", "prompt_version")):
                raise ValueError("B requires model and prompt version")
            if any(row.get(k) is not None for k in METRICS[3:5]):
                raise ValueError("B cannot contain human timings")
        elif row.get("ai_runtime_seconds") is not None:
            raise ValueError("A/C cannot contain standalone B runtime")
    return rows


def summarize(data):
    groups = {}
    for row in score_rows(data):
        key = tuple(row.get(k) or "" for k in GROUP)
        groups.setdefault(key, []).append(row)
    output = []
    for key, rows in sorted(groups.items()):
        for metric in METRICS:
            if (key[4] == "B" and metric in METRICS[3:5]) or (
                key[4] != "B" and metric == "ai_runtime_seconds"
            ):
                continue
            values = [r[metric] for r in rows if r.get(metric) is not None]
            output.append({**dict(zip(GROUP, key)), "metric": metric, "synthetic_only": True,
                           "total": len(rows), "n": len(values),
                           "missing": len(rows) - len(values),
                           "mean": mean(values) if values else None,
                           "median": median(values) if values else None,
                           "sd": stdev(values) if len(values) > 1 else None})
    return output


def paired_anova(data, metric="f1"):
    """Two-level repeated-measures ANOVA demo, F = paired t squared.

    Only for an explicitly paired synthetic design with one reference stratum.
    Real design, counterbalancing, exclusions and sample size require approval.
    """
    if data.get("design") != "paired_ac":
        raise ValueError("Explicit paired_ac design required")
    if metric not in METRICS[:5]:
        raise ValueError("Invalid paired human metric")
    rows = [r for r in score_rows(data) if r["condition"] in {"A", "C"}]
    if len({tuple(r[k] for k in STRATUM) for r in rows}) != 1:
        raise ValueError("Paired analysis requires one case/reference/rubric stratum")
    if any(len({(r.get("model"), r.get("prompt_version")) for r in rows
                if r["condition"] == condition}) > 1 for condition in ("A", "C")):
        raise ValueError("Paired analysis requires one setup per condition")
    pairs = {}
    for row in rows:
        participant = row.get("participant_id")
        if not isinstance(participant, str) or not participant.strip():
            raise ValueError("Paired analysis requires pseudonymous participant IDs")
        pair = pairs.setdefault(participant, {})
        if row["condition"] in pair:
            raise ValueError("Repeated condition for one participant")
        pair[row["condition"]] = row.get(metric)
    diffs = [p["C"] - p["A"] for p in pairs.values()
             if p.get("A") is not None and p.get("C") is not None]
    n = len(diffs)
    result = {"metric": metric, "complete_pairs": n, "incomplete_pairs": len(pairs) - n,
              "mean_c_minus_a": mean(diffs) if diffs else None,
              "f": None, "df1": 1, "df2": n - 1 if n >= 2 else None, "p": None}
    if n < 3:
        return {**result, "status": "insufficient_pairs"}
    sd = stdev(diffs)
    if sd == 0:
        return {**result, "status": "zero_difference_variance"}
    result["f"] = (mean(diffs) / (sd / math.sqrt(n))) ** 2
    try:
        from scipy.stats import f
    except ImportError:
        return {**result, "status": "scipy_required_for_p"}
    result["p"] = float(f.sf(result["f"], 1, n - 1))
    return {**result, "status": "synthetic_demo_only"}


def inspect_database(path):
    """Read-only coverage counts. No participant IDs, findings or scores exported."""
    path = Path(path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "investigation_sessions" not in tables:
            raise ValueError("No investigation_sessions table")
        sessions = [{"condition": mode, "status": status, "n": n}
                    for mode, status, n in db.execute(
                        "SELECT mode, status, COUNT(*) FROM investigation_sessions GROUP BY mode, status")]
        typed = 0
        total = 0
        for (raw,) in db.execute("SELECT findings FROM investigation_sessions "
                                 "WHERE status='finalised' AND mode IN ('A','C')"):
            total += 1
            try:
                report = json.loads(raw) if raw is not None else None
            except (ValueError, TypeError):
                continue
            typed += isinstance(report, dict) and isinstance(report.get("reported_iocs"), list)
        submits = None
        if "telemetry_events" in tables:
            submits = db.execute("SELECT COUNT(DISTINCT e.session_id) FROM telemetry_events e "
                                 "JOIN investigation_sessions s ON s.id=e.session_id "
                                 "WHERE e.event_type='submit' AND s.status='finalised' AND s.mode IN ('A','C')").fetchone()[0]
        return {"sessions": sessions, "finalised_ac": total, "ac_with_typed_list": typed,
                "telemetry_table_present": "telemetry_events" in tables,
                "ac_with_submit": submits, "scores_extracted": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--scores", type=Path)
    source.add_argument("--db", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--paired-anova", action="store_true")
    args = parser.parse_args()
    if args.db:
        if args.csv or args.paired_anova:
            parser.error("Database mode is coverage inspection only")
        result = inspect_database(args.db)
    else:
        data = json.loads(args.scores.read_text(encoding="utf-8"))
        summary = summarize(data)
        result = {"synthetic_only": True, "summary": summary}
        if args.paired_anova:
            result["paired_anova"] = paired_anova(data)
        if args.csv:
            args.csv.parent.mkdir(parents=True, exist_ok=True)
            with args.csv.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=list(summary[0]))
                writer.writeheader()
                writer.writerows(summary)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
