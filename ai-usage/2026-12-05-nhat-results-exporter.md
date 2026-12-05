# AI Usage Log - SCRUM-60 results exporter (student review draft)

- Date: 2026-12-05.
- Tool: ChatGPT (GPT-6.2).
- Purpose: Learn how to connect the existing SQLite schema, evaluation adapter and statistical analysis without waiting for participant data.
- Request: Review the latest GitHub implementation and begin the independent results exporter work.
- AI assistance: Reviewed main `a8f898036fe9f8ae49e76a96db98acab62bc4310`; drafted example `results_exporter.py` and `test_results_exporter.py`. The exporter reads a single explicitly synthetic scenario/version using SQLite read-only mode, calls the existing adapter, separates unavailable sessions, preserves null timings, and produces adapter-shaped score rows. It is not enabled for real research data. Coverage counts include unavailable sessions; the existing statistical summary describes scored sessions only. No participant matching or paired design is inferred. No raw findings or truth values are exported. This does not verify full telemetry semantics, provenance of synthetic labels, case-owner approval, or the actual human trial protocol.
- AI-assisted verification: Ran 15 synthetic integration tests in an isolated temporary repository layout using Python 3.13.5. The four dependency Git blob hashes matched main: metric_scoring.py `b97eb5d4a3a69b9a6ec886aa6569caa30e0c491b`, report_adapter.py `0b8cd00893f5776650724314556849fc74378249`, statistical_analysis.py `186f3aadfd87da89f3df538e0c95dcbfec39a97c`, 001_telemetry.sql `cee22ee042f05cc3fc968fa7f420bd084149cf79`.
- Student review, modifications and local verification: Pending. Review the example, record your own design decisions and modifications, run the tests locally, and record the actual result. Discuss intended AI use with supervisor/client in accordance with the unit guideline. No independent implementation or final declaration is claimed by this draft.

## AI-assisted test output

Command: `python -m unittest discover -s research/evaluation -p "test_results_exporter.py" -v`

```text
test_ac_and_b_flow_into_statistics (test_results_exporter.ResultsExporterTests.test_ac_and_b_flow_into_statistics) ... ok
test_b_events_and_a_ai_exposure_rejected (test_results_exporter.ResultsExporterTests.test_b_events_and_a_ai_exposure_rejected) ... ok
test_cli_export_and_no_overwrite (test_results_exporter.ResultsExporterTests.test_cli_export_and_no_overwrite) ... ok
test_event_after_submit_rejected (test_results_exporter.ResultsExporterTests.test_event_after_submit_rejected) ... ok
test_invalid_event_metadata_rejected (test_results_exporter.ResultsExporterTests.test_invalid_event_metadata_rejected) ... ok
test_legacy_b_is_excluded_for_sha1_reference (test_results_exporter.ResultsExporterTests.test_legacy_b_is_excluded_for_sha1_reference) ... ok
test_malformed_json_excluded_without_leaking_content (test_results_exporter.ResultsExporterTests.test_malformed_json_excluded_without_leaking_content) ... ok
test_missing_and_active_are_not_zero (test_results_exporter.ResultsExporterTests.test_missing_and_active_are_not_zero) ... ok
test_missing_telemetry_table_keeps_timing_null (test_results_exporter.ResultsExporterTests.test_missing_telemetry_table_keeps_timing_null) ... ok
test_non_synthetic_and_mixed_version_rejected (test_results_exporter.ResultsExporterTests.test_non_synthetic_and_mixed_version_rejected) ... ok
test_read_only_and_no_missing_db_creation (test_results_exporter.ResultsExporterTests.test_read_only_and_no_missing_db_creation) ... ok
test_unknown_evidence_is_excluded (test_results_exporter.ResultsExporterTests.test_unknown_evidence_is_excluded) ... ok
test_wrong_b_identity_and_mode_rejected (test_results_exporter.ResultsExporterTests.test_wrong_b_identity_and_mode_rejected) ... ok
test_wrong_hash_rejected_even_with_no_sessions (test_results_exporter.ResultsExporterTests.test_wrong_hash_rejected_even_with_no_sessions) ... ok
test_wrong_submit_id_rejected (test_results_exporter.ResultsExporterTests.test_wrong_submit_id_rejected) ... ok

----------------------------------------------------------------------
Ran 15 tests in 1.460s

OK

```
