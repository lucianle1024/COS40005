"""Tests for the Condition B runner using a stubbed model response."""

import json
import tempfile
import unittest
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from urllib.error import URLError
from unittest.mock import patch

from pydantic import ValidationError

from app.ai.condition_b_eval import (
    AVAILABLE_MODELS,
    OLLAMA_MODELS,
    OPENROUTER_DEFAULT_MODEL,
    ConditionBModelAnalysis,
    ConditionBResult,
    analyze_condition_b,
    _generate_openrouter_content,
    _generate_ollama_content,
    main,
    run_interactive_cli,
    run_condition_b_evaluation,
)
from app.schemas.scenario import ScenarioInput


@dataclass
class StubResponse:
    parsed: object | None
    text: str | None


class StubModels:
    def __init__(self, response: StubResponse):
        self.response = response
        self.request: dict[str, object] = {}

    def generate_content(
        self,
        *,
        model: str,
        contents: str,
        config: dict[str, object],
    ) -> StubResponse:
        self.request = {
            "model": model,
            "contents": contents,
            "config": config,
        }
        return self.response


class StubClient:
    def __init__(self, models: StubModels):
        self.models = models


class ConditionBEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.scenario = ScenarioInput.model_validate(
            {
                "id": "case-demo",
                "version": "0.1",
                "title": "Synthetic network event",
                "evidence": [
                    {
                        "id": "E01",
                        "type": "network",
                        "text": "Connection attempt to 192.0.2.45",
                    }
                ],
            }
        )
        self.analysis = ConditionBModelAnalysis(
            summary="The evidence records a connection attempt.",
            reported_iocs=[
                {
                    "type": "ip",
                    "value": "192.0.2.45",
                    "evidence_ids": ["E01"],
                    "confidence": "Medium",
                }
            ],
            timeline=[
                {
                    "timestamp": "2026-10-08T03:12:00Z",
                    "description": "A connection attempt was recorded.",
                    "evidence_ids": ["E01"],
                }
            ],
            recommended_actions=["Review related network records."],
        )

    def test_uses_shared_scenario_and_returns_scoreable_metadata(self):
        models = StubModels(StubResponse(parsed=self.analysis, text=None))
        with patch.dict("os.environ", {"GEMINI_MODEL": "test-model"}, clear=True):
            result = analyze_condition_b(
                self.scenario,
                client=StubClient(models),
            )

        self.assertEqual(result.scenario_id, "case-demo")
        self.assertEqual(result.scenario_version, "0.1")
        self.assertEqual(result.condition, "B")
        self.assertEqual(result.model, "test-model")
        self.assertEqual(result.prompt_version, "condition-b-v4")
        self.assertGreaterEqual(result.run_duration_ms, 0)
        self.assertEqual(
            result.reported_iocs[0].model_dump(),
            {
                "type": "ip",
                "value": "192.0.2.45",
                "evidence_ids": ["E01"],
                "confidence": "Medium",
            },
        )
        self.assertIn('"id":"case-demo"', models.request["contents"])
        self.assertIn("E01", models.request["contents"])
        self.assertEqual(models.request["model"], "test-model")
        self.assertEqual(models.request["config"]["temperature"], 0.0)

    def test_explicit_model_selection_is_used_and_recorded(self):
        models = StubModels(StubResponse(parsed=self.analysis, text=None))
        result = analyze_condition_b(
            self.scenario,
            client=StubClient(models),
            model="test-model-selected",
        )

        self.assertEqual(models.request["model"], "test-model-selected")
        self.assertEqual(result.model, "test-model-selected")

    def test_ollama_model_runs_without_api_key_and_records_model(self):
        response_json = self.analysis.model_dump_json()
        with patch.dict("os.environ", {}, clear=True), patch(
            "app.ai.condition_b_eval._generate_ollama_content",
            return_value=response_json,
        ) as generate:
            result = analyze_condition_b(self.scenario, model=OLLAMA_MODELS[0])

        self.assertEqual(result.model, OLLAMA_MODELS[0])
        generate.assert_called_once()

    def test_ollama_request_uses_local_chat_api_and_json_schema(self):
        response_body = json.dumps(
            {"message": {"content": self.analysis.model_dump_json()}}
        ).encode("utf-8")
        with patch(
            "app.ai.condition_b_eval.urllib.request.urlopen",
            return_value=BytesIO(response_body),
        ) as urlopen:
            content = _generate_ollama_content(
                OLLAMA_MODELS[0],
                "system prompt",
                "scenario content",
            )

        self.assertEqual(content, self.analysis.model_dump_json())
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], OLLAMA_MODELS[0])
        self.assertEqual(body["messages"][0]["content"], "system prompt")
        self.assertEqual(body["messages"][1]["content"], "scenario content")
        self.assertEqual(body["options"]["num_ctx"], 32768)
        self.assertEqual(
            body["format"],
            ConditionBModelAnalysis.model_json_schema(),
        )

    def test_ollama_timeout_is_reported_as_model_unavailable(self):
        with patch(
            "app.ai.condition_b_eval.urllib.request.urlopen",
            side_effect=TimeoutError(),
        ):
            with self.assertRaisesRegex(RuntimeError, "did not respond within 300 seconds"):
                _generate_ollama_content(
                    OLLAMA_MODELS[0],
                    "system prompt",
                    "scenario content",
                )

    def test_ollama_connection_error_explains_local_service_requirement(self):
        with patch(
            "app.ai.condition_b_eval.urllib.request.urlopen",
            side_effect=URLError("connection refused"),
        ):
            with self.assertRaisesRegex(RuntimeError, "make sure Ollama is running"):
                _generate_ollama_content(
                    OLLAMA_MODELS[0],
                    "system prompt",
                    "scenario content",
                )

    def test_openrouter_request_uses_cloud_endpoint_and_restricts_data_collection(self):
        response_body = json.dumps(
            {
                "choices": [
                    {"message": {"content": self.analysis.model_dump_json()}}
                ]
            }
        ).encode("utf-8")
        with patch(
            "app.ai.condition_b_eval.urllib.request.urlopen",
            return_value=BytesIO(response_body),
        ) as urlopen:
            content = _generate_openrouter_content(
                OPENROUTER_DEFAULT_MODEL,
                "system prompt",
                "scenario content",
                api_key="test-key",
            )

        self.assertEqual(content, self.analysis.model_dump_json())
        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://openrouter.ai/api/v1/chat/completions",
        )
        self.assertEqual(request.headers["Authorization"], "Bearer test-key")
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(body["model"], OPENROUTER_DEFAULT_MODEL)
        self.assertEqual(body["provider"], {"data_collection": "deny"})
        self.assertEqual(body["messages"][0]["content"], "system prompt")
        self.assertEqual(body["messages"][1]["content"], "scenario content")

    def test_openrouter_provider_uses_key_and_returns_validated_report(self):
        with patch.dict(
            "os.environ",
            {"OPENROUTER_API_KEY": "test-key"},
            clear=True,
        ), patch(
            "app.ai.condition_b_eval._generate_openrouter_content",
            return_value=self.analysis.model_dump_json(),
        ) as generate:
            result = analyze_condition_b(
                self.scenario,
                model=OPENROUTER_DEFAULT_MODEL,
                provider="openrouter",
            )

        self.assertEqual(result.model, OPENROUTER_DEFAULT_MODEL)
        self.assertEqual(result.prompt_version, "condition-b-v4")
        generate.assert_called_once()

    def test_openrouter_provider_requires_api_key(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "OPENROUTER_API_KEY"):
                analyze_condition_b(
                    self.scenario,
                    model=OPENROUTER_DEFAULT_MODEL,
                    provider="openrouter",
                )

    def test_large_scenario_is_analyzed_in_batches_with_exact_citations(self):
        scenario = ScenarioInput(
            id="large-case",
            version="1",
            title="Large case",
            evidence=[
                {"id": "EVENT-1", "type": "log", "text": "a" * 60000},
                {"id": "EVENT-2", "type": "log", "text": "b" * 60000},
            ],
        )
        first = self.analysis.model_copy(deep=True)
        second = self.analysis.model_copy(deep=True)
        first.reported_iocs[0].evidence_ids = ["EVENT-1"]
        first.timeline[0].evidence_ids = ["EVENT-1"]
        second.reported_iocs[0].evidence_ids = ["EVENT-2"]
        second.timeline[0].evidence_ids = ["EVENT-2"]
        with patch.dict(
            "os.environ",
            {"OPENROUTER_API_KEY": "test-key"},
            clear=True,
        ), patch(
            "app.ai.condition_b_eval._generate_openrouter_content",
            side_effect=[first.model_dump_json(), second.model_dump_json()],
        ) as generate:
            result = analyze_condition_b(
                scenario,
                model=OPENROUTER_DEFAULT_MODEL,
                provider="openrouter",
            )

        self.assertEqual(generate.call_count, 2)
        self.assertEqual(
            {
                evidence_id
                for ioc in result.reported_iocs
                for evidence_id in ioc.evidence_ids
            },
            {"EVENT-1", "EVENT-2"},
        )
        self.assertEqual(
            {event.evidence_ids[0] for event in result.timeline},
            {"EVENT-1", "EVENT-2"},
        )
        self.assertIn("Batch 1 of 2", result.summary)
        self.assertIn("Batch 2 of 2", result.summary)

    def test_interactive_model_command_selects_model_for_run(self):
        commands = iter(
            ["/model", "2", "/run", "scenario.json", "result.json", "/quit"]
        )
        prompts = []
        output = []
        with patch(
            "app.ai.condition_b_eval.run_condition_b_evaluation",
            return_value=SimpleNamespace(model=AVAILABLE_MODELS[1]),
        ) as run:
            run_interactive_cli(
                input_fn=lambda prompt: prompts.append(prompt) or next(commands),
                output_fn=output.append,
            )

        run.assert_called_once_with(
            "scenario.json",
            "result.json",
            model=AVAILABLE_MODELS[1],
        )
        self.assertGreaterEqual(len(AVAILABLE_MODELS), 5)
        self.assertTrue(any(AVAILABLE_MODELS[1] in line for line in output))

    def test_interactive_model_picker_reprompts_on_invalid_choice(self):
        commands = iter(["/model", "0", "6", "1", "/quit"])
        prompts = []
        output = []
        run_interactive_cli(
            input_fn=lambda prompt: prompts.append(prompt) or next(commands),
            output_fn=output.append,
        )

        self.assertTrue(any("Choose a number from 1 to 5" in line for line in output))

    def test_cli_model_option_is_forwarded_to_runner(self):
        with patch(
            "app.ai.condition_b_eval.run_condition_b_evaluation"
        ) as run:
            main(["scenario.json", "result.json", "--model", AVAILABLE_MODELS[2]])

        run.assert_called_once_with(
            Path("scenario.json"),
            Path("result.json"),
            model=AVAILABLE_MODELS[2],
        )

    def test_rejects_unknown_evidence_references(self):
        invalid_analysis = self.analysis.model_copy(deep=True)
        invalid_analysis.reported_iocs[0].evidence_ids = ["NOT-IN-SCENARIO"]
        client = StubClient(
            StubModels(StubResponse(parsed=invalid_analysis, text=None))
        )

        with self.assertRaisesRegex(ValueError, "unknown evidence IDs"):
            analyze_condition_b(self.scenario, client=client)

    def test_normalizes_case_one_ordinal_citations_to_canonical_ids(self):
        scenario = ScenarioInput.model_validate(
            {
                "id": "case-demo",
                "version": "0.1",
                "title": "Synthetic events",
                "evidence": [
                    {"id": "EVENT-1", "type": "log", "text": "First event"},
                    {"id": "EVENT-2", "type": "log", "text": "Second event"},
                ],
            }
        )
        analysis_data = self.analysis.model_dump()
        analysis_data["reported_iocs"][0]["evidence_ids"] = ["1"]
        analysis_data["timeline"][0]["evidence_ids"] = ["2"]
        analysis = ConditionBModelAnalysis.model_validate(analysis_data)
        client = StubClient(
            StubModels(StubResponse(parsed=analysis, text=None))
        )

        result = analyze_condition_b(scenario, client=client)

        self.assertEqual(result.reported_iocs[0].evidence_ids, ["EVENT-1"])
        self.assertEqual(result.timeline[0].evidence_ids, ["EVENT-2"])

    def test_does_not_normalize_nonmatching_numeric_evidence_references(self):
        scenario = ScenarioInput.model_validate(
            {
                "id": "case-demo",
                "version": "0.1",
                "title": "Synthetic events",
                "evidence": [
                    {"id": "EVENT-1", "type": "log", "text": "First event"},
                    {"id": "CUSTOM-2", "type": "log", "text": "Second event"},
                ],
            }
        )
        analysis_data = self.analysis.model_dump()
        analysis_data["reported_iocs"][0]["evidence_ids"] = ["2"]
        client = StubClient(
            StubModels(
                StubResponse(
                    parsed=ConditionBModelAnalysis.model_validate(analysis_data),
                    text=None,
                )
            )
        )

        with self.assertRaisesRegex(ValueError, "unknown evidence IDs: 2"):
            analyze_condition_b(scenario, client=client)


    def test_accepts_sha1_ioc_in_version_two_contract(self):
        analysis_data = self.analysis.model_dump()
        analysis_data["reported_iocs"].append(
            {
                "type": "sha1",
                "value": "a" * 40,
                "evidence_ids": ["E01"],
                "confidence": "Medium",
            }
        )
        analysis = ConditionBModelAnalysis.model_validate(analysis_data)
        client = StubClient(
            StubModels(StubResponse(parsed=analysis, text=None))
        )

        result = analyze_condition_b(self.scenario, client=client)

        self.assertEqual(result.prompt_version, "condition-b-v4")
        self.assertEqual(result.reported_iocs[-1].type, "sha1")

    def test_rejects_ioc_types_outside_the_scoring_contract(self):
        with self.assertRaises(ValidationError):
            ConditionBModelAnalysis(
                summary="Unsupported IOC type.",
                reported_iocs=[
                    {
                        "type": "registry_key",
                        "value": "HKLM\\Software\\Example",
                        "evidence_ids": ["E01"],
                        "confidence": "High",
                    }
                ],
                timeline=[],
                recommended_actions=[],
            )

    def test_validates_json_text_when_provider_has_no_parsed_value(self):
        models = StubModels(
            StubResponse(parsed=None, text=self.analysis.model_dump_json())
        )
        result = analyze_condition_b(
            self.scenario,
            client=StubClient(models),
        )

        self.assertEqual(result.reported_iocs[0].type, "ip")

    def test_requires_credentials_without_an_injected_client(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(EnvironmentError, "GEMINI_API_KEY"):
                analyze_condition_b(self.scenario)

    def test_rejects_empty_provider_response(self):
        client = StubClient(
            StubModels(StubResponse(parsed=None, text=None))
        )

        with self.assertRaisesRegex(ValueError, "no structured response"):
            analyze_condition_b(self.scenario, client=client)

    def test_file_runner_reads_shared_schema_and_writes_result(self):
        result = ConditionBResult(
            **self.analysis.model_dump(),
            scenario_id=self.scenario.id,
            scenario_version=self.scenario.version,
            model="test-model",
            prompt_version="condition-b-v4",
            run_duration_ms=12,
        )
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "scenario.json"
            output_path = Path(directory) / "result.json"
            input_path.write_text(self.scenario.model_dump_json(), encoding="utf-8")
            with patch(
                "app.ai.condition_b_eval.analyze_condition_b",
                return_value=result,
            ) as analyze:
                written_result = run_condition_b_evaluation(input_path, output_path)

            self.assertEqual(written_result, result)
            analyze.assert_called_once()
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(report["scenario_id"], "case-demo")
            self.assertEqual(report["reported_iocs"][0]["type"], "ip")


if __name__ == "__main__":
    unittest.main()
