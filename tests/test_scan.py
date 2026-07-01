import importlib.util
import json
import os
import stat
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).parents[1] / "skills" / "scan-ai-visibility" / "scripts" / "clientory_scan.py"
SPEC = importlib.util.spec_from_file_location("clientory_scan", SCRIPT)
scan = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
sys.modules[SPEC.name] = scan
SPEC.loader.exec_module(scan)


PROFILE = {
    "name": "Northstar Immigration Law",
    "industry": "immigration law firm",
    "locations": [{"city": "Chicago", "region": "Illinois", "country": "US"}],
    "services": ["employment visas", "green cards"],
    "specialties": ["H-1B petitions"],
    "deliverables": ["H-1B petition"],
    "audiences": ["HR managers"],
    "industries_served": ["technology"],
    "competitors": [],
    "aliases": ["Northstar Immigration"],
}


class ScanTests(unittest.TestCase):
    def test_profile_validation(self):
        self.assertEqual(scan.validate_profile(PROFILE), [])
        broken = dict(PROFILE, services=[])
        self.assertIn("services must be a non-empty array of strings", scan.validate_profile(broken))

    def test_profile_rejects_non_law_industry_and_broad_services(self):
        non_law = dict(PROFILE, industry="accounting firm")
        self.assertTrue(any("law firms only" in error for error in scan.validate_profile(non_law)))
        broad = dict(PROFILE, services=["immigration law"])
        self.assertTrue(any("concrete legal matters" in error for error in scan.validate_profile(broad)))

    def test_exact_mention_and_quality(self):
        response = "1. Northstar Immigration Law — Chicago counsel known for employment visas."
        result = scan.analyze_mention(response, PROFILE, "best employment visas lawyer in Chicago")
        self.assertTrue(result["mentioned"])
        self.assertEqual(result["rank"], 1)
        self.assertEqual(result["quality_score"], 4)
        self.assertEqual(result["quality_label"], "Strongly recommended")

    def test_generic_words_do_not_create_false_mention(self):
        result = scan.analyze_mention("A local immigration law firm may be able to help.", PROFILE, "Who can help?")
        self.assertFalse(result["mentioned"])

    def test_extracts_ranked_competitors_and_builds_share_of_voice(self):
        response = "\n".join([
            "1. Northstar Immigration Law — employment visa counsel in Chicago.",
            "2. Lakeshore Immigration Group — another regional option.",
            "3. Capitol Visa Law — handles work visa matters.",
        ])
        entities = scan.extract_ranked_entities(response, PROFILE)
        self.assertEqual([entity["name"] for entity in entities], ["Lakeshore Immigration Group", "Capitol Visa Law"])
        self.assertEqual([entity["rank"] for entity in entities], [2, 3])
        prompt = {"id": "p01", "category": "category_geo", "text": "Who handles employment visas in Chicago?"}
        analysis = scan.analyze_mention(response, PROFILE, prompt["text"])
        result = {"prompt_id": "p01", "provider_id": "openai", "analysis": analysis, "entities": entities}
        summary = scan.build_competitor_analysis(PROFILE, [prompt], [result])
        self.assertEqual(summary["target_mentions"], 1)
        self.assertEqual(summary["target_share_of_voice"], 33.3)
        self.assertEqual(summary["leading_competitor"], "Lakeshore Immigration Group")

    def test_composite_scoring(self):
        results = [
            {"provider_id": "a", "mode": "memory", "analysis": {"mentioned": True, "quality_score": 4}, "error": None},
            {"provider_id": "a", "mode": "memory", "analysis": {"mentioned": False, "quality_score": 0}, "error": None},
            {"provider_id": "b", "mode": "web", "analysis": {"mentioned": True, "quality_score": 2}, "error": None},
            {"provider_id": "b", "mode": "web", "analysis": {"mentioned": True, "quality_score": 3}, "error": None},
        ]
        scores = scan.compute_scores(results)
        self.assertEqual(scores["memory_coverage"], 50.0)
        self.assertEqual(scores["web_coverage"], 100.0)
        self.assertEqual(scores["quality_average"], 3.0)
        self.assertEqual(scores["total"], 75)

    def test_action_plan_is_tied_to_prompt_provider_and_competitor_evidence(self):
        prompt_summaries = [
            {"prompt": "Who handles employment visas in Chicago?", "mentions": 0, "total_results": 2},
            {"prompt": "Who handles green cards in Chicago?", "mentions": 1, "total_results": 2},
        ]
        scores = {
            "total": 45,
            "providers": {
                "openai": {"coverage": 25.0, "mentions": 1, "total": 4},
                "gemini": {"coverage": 50.0, "mentions": 2, "total": 4},
            },
        }
        quality = {"mentions": 3, "signal_rates": {"service_matched": 33.3}}
        competitors = {
            "leading_competitor": "Lakeshore Immigration Group",
            "competitors": [{"name": "Lakeshore Immigration Group", "mentions": 5, "share_of_voice": 50.0}],
        }
        plan = scan.build_action_plan(PROFILE, scores, quality, prompt_summaries, competitors)
        rendered = json.dumps(plan)
        self.assertIn("Who handles employment visas in Chicago?", rendered)
        self.assertIn("openai: 1/4 (25.0%)", rendered)
        self.assertIn("Lakeshore Immigration Group", rendered)
        self.assertTrue(all(item["actions"] and item["success_metric"] for item in plan))

    def test_all_provider_failures_do_not_produce_visibility_score(self):
        results = [
            {"provider_id": "a", "mode": "memory", "analysis": {"mentioned": False, "quality_score": 0}, "error": "HTTP 401"},
        ]
        scores = scan.compute_scores(results)
        self.assertIsNone(scores["memory_coverage"])
        self.assertIsNone(scores["total"])
        self.assertEqual(scores["successful_results"], 0)

    def test_fallback_can_fill_default_prompt_count(self):
        prompts = scan.fallback_prompts(PROFILE)
        self.assertGreaterEqual(len(prompts), 10)

    def test_prompt_generation_provider_error_fails_fast(self):
        provider = scan.Provider("mock", "Mock", "openai-chat", "https://example.test/v1", "mock-model", "MOCK_KEY")
        client = scan.ProviderClient(provider)
        with mock.patch.object(client, "complete", side_effect=scan.ProviderRequestError("HTTP 401: provider authentication failed")):
            with self.assertRaises(scan.ProviderRequestError):
                scan.generate_prompts(PROFILE, client, 10)

    def test_scan_stops_after_first_rejected_provider_request(self):
        provider = scan.Provider("mock", "Mock", "openai-chat", "https://example.test/v1", "mock-model", "MOCK_KEY", "web", "native")
        prompts = [{"id": "p01", "category": "brand", "text": "What do people say about Northstar Immigration Law?"}]
        with mock.patch.dict(os.environ, {"MOCK_KEY": "secret"}, clear=True), mock.patch.object(scan.ProviderClient, "complete", side_effect=scan.ProviderAuthenticationError("HTTP 401: provider authentication failed")) as complete:
            with self.assertRaises(scan.ProviderAuthenticationError):
                scan.run_scan(PROFILE, [provider], prompts, 4)
        self.assertEqual(complete.call_count, 1)

    def test_reviewed_prompt_file_accepts_edits_and_reassigns_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prompts.json"
            path.write_text(json.dumps({
                "generated_by": "openai",
                "prompts": [
                    {"id": "old", "category": "Service Area", "text": "Who handles complex H-1B transfers in Chicago?"},
                    {"category": "custom", "text": "Which firms help healthcare employers obtain work visas?"},
                ],
            }), encoding="utf-8")
            prompts, source = scan.read_prompt_file(str(path))
        self.assertEqual(source, "openai")
        self.assertEqual([item["id"] for item in prompts], ["p01", "p02"])
        self.assertEqual(prompts[0]["category"], "service_area")

    def test_built_in_providers_default_to_real_web_tools(self):
        providers = {provider.id: provider for provider in scan.builtin_providers()}
        self.assertEqual(providers["openai"].protocol, "openai-responses")
        self.assertEqual(providers["openai"].search_tool, "web_search")
        self.assertEqual(providers["anthropic"].search_tool, "web_search_20250305")
        self.assertEqual(providers["gemini"].search_tool, "google_search")
        self.assertEqual(providers["xai"].search_tool, "web_search")
        self.assertEqual(providers["perplexity"].search_tool, "native")
        self.assertEqual(providers["openrouter"].search_tool, "openrouter:web_search")
        self.assertTrue(all(provider.mode == "web" for provider in providers.values()))

    def test_openai_responses_web_search_payload(self):
        provider = scan.Provider("openai", "OpenAI", "openai-responses", "https://api.openai.com/v1", "model", "OPENAI_API_KEY", "web", "web_search")
        response = {"output": [{"type": "message", "content": [{"type": "output_text", "text": "answer"}]}]}
        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "secret"}, clear=True), mock.patch.object(scan, "post_json", return_value=response) as post:
            text = scan.ProviderClient(provider).complete("question", "instructions", grounded=True)
        self.assertEqual(text, "answer")
        url, _, payload = post.call_args.args
        self.assertEqual(url, "https://api.openai.com/v1/responses")
        self.assertEqual(payload["tools"], [{"type": "web_search"}])

    def test_other_provider_web_search_payloads(self):
        cases = [
            (
                scan.Provider("anthropic", "Anthropic", "anthropic", "https://api.anthropic.com/v1", "model", "ANTHROPIC_API_KEY", "web", "web_search_20250305"),
                {"content": [{"type": "text", "text": "answer"}]},
                lambda payload: payload["tools"][0]["type"] == "web_search_20250305",
            ),
            (
                scan.Provider("gemini", "Gemini", "gemini", "https://generativelanguage.googleapis.com/v1beta", "model", "GOOGLE_API_KEY", "web", "google_search"),
                {"steps": [{"type": "model_output", "content": [{"type": "text", "text": "answer"}]}]},
                lambda payload: payload["tools"] == [{"type": "google_search"}],
            ),
            (
                scan.Provider("openrouter", "OpenRouter", "openai-chat", "https://openrouter.ai/api/v1", "model", "OPENROUTER_API_KEY", "web", "openrouter:web_search"),
                {"choices": [{"message": {"content": "answer"}}]},
                lambda payload: payload["tools"] == [{"type": "openrouter:web_search"}],
            ),
        ]
        for provider, response, assertion in cases:
            with self.subTest(provider=provider.id), mock.patch.dict(os.environ, {provider.api_key_env: "secret"}, clear=True), mock.patch.object(scan, "post_json", return_value=response) as post:
                text = scan.ProviderClient(provider).complete("question", grounded=True)
                self.assertEqual(text, "answer")
                self.assertTrue(assertion(post.call_args.args[2]))

    def test_private_credentials_file_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "credentials.env"
            scan.save_provider_key("openai", secret="test-secret", path=path)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            with mock.patch.dict(os.environ, {}, clear=True):
                scan.load_saved_credentials(path)
                self.assertEqual(os.environ.get("OPENAI_API_KEY"), "test-secret")

    def test_preview_uses_plain_language_and_web_status(self):
        with tempfile.TemporaryDirectory() as directory:
            profile_path = Path(directory) / "profile.json"
            profile_path.write_text(json.dumps(PROFILE), encoding="utf-8")
            prompts_path = Path(directory) / "prompts.json"
            prompts_path.write_text(json.dumps({"prompts": [
                {"category": "brand", "text": "What do people say about Northstar Immigration Law?"}
            ]}), encoding="utf-8")
            output = StringIO()
            with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "secret", "HOME": directory}, clear=True), redirect_stdout(output):
                status = scan.main(["scan", "--profile", str(profile_path), "--prompts", str(prompts_path), "--output-dir", str(Path(directory) / "report"), "--providers", "openai"])
            rendered = output.getvalue()
            self.assertEqual(status, 2)
            self.assertIn("Planned model requests: 1", rendered)
            self.assertIn("Approved client questions: 1", rendered)
            self.assertIn("Web search: enabled", rendered)
            self.assertNotIn("logical", rendered.lower())
            self.assertNotIn("memory-only", rendered.lower())

    def test_prompt_generation_preview_makes_no_request(self):
        with tempfile.TemporaryDirectory() as directory:
            profile_path = Path(directory) / "profile.json"
            profile_path.write_text(json.dumps(PROFILE), encoding="utf-8")
            output = StringIO()
            with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "secret", "HOME": directory}, clear=True), mock.patch.object(scan.ProviderClient, "complete") as complete, redirect_stdout(output):
                status = scan.main([
                    "prepare-prompts", "--profile", str(profile_path),
                    "--output", str(Path(directory) / "prompts.json"),
                    "--provider", "openai",
                ])
            self.assertEqual(status, 2)
            self.assertEqual(complete.call_count, 0)
            self.assertIn("Web search: disabled", output.getvalue())
            self.assertIn("Planned model requests: 1", output.getvalue())

    def test_custom_provider_requires_environment_key(self):
        config = {"providers": [{
            "id": "custom", "name": "Custom", "protocol": "openai-chat",
            "base_url": "https://example.test/v1", "model": "model",
            "api_key_env": "CUSTOM_TEST_KEY", "mode": "memory",
        }]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=True):
                providers = scan.load_providers(str(path))
                custom = next(provider for provider in providers if provider.id == "custom")
                self.assertFalse(custom.configured)
            with mock.patch.dict(os.environ, {"CUSTOM_TEST_KEY": "secret"}, clear=True):
                providers = scan.load_providers(str(path))
                custom = next(provider for provider in providers if provider.id == "custom")
                self.assertTrue(custom.configured)
                self.assertNotIn("secret", json.dumps(custom.public_dict()))

    def test_custom_provider_rejects_insecure_remote_url(self):
        config = {"providers": [{
            "id": "custom", "name": "Custom", "protocol": "openai-chat",
            "base_url": "http://example.test/v1", "model": "model",
            "api_key_env": "CUSTOM_TEST_KEY", "mode": "memory",
        }]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "providers.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaises(scan.ScanError):
                scan.load_providers(str(path))

    def test_markdown_escapes_untrusted_profile_and_prompt_text(self):
        prompt = {"id": "p01", "category": "test", "text": "unsafe | <tag>"}
        profile = dict(PROFILE, name="<script>alert(1)</script>")
        analysis = scan.analyze_mention("", profile, prompt["text"])
        results = [{"prompt_id": "p01", "provider_id": "mock", "provider_name": "Mock", "mode": "memory", "response": "", "error": None, "analysis": analysis, "entities": []}]
        report = {
            "generated_at": "2026-01-01T00:00:00Z",
            "profile": profile,
            "scores": {"total": 0, "memory_coverage": 0, "web_coverage": None, "quality_average": None, "providers": {"mock": {"mode": "memory", "mentions": 0, "total": 1, "coverage": 0, "failures": 0, "top_rank": None, "average_rank": None, "top_three_mentions": 0, "average_quality": None}}},
            "recommendations": [],
            "prompts": [prompt],
            "results": results,
            "quality_summary": scan.build_quality_summary(results),
            "prompt_summaries": scan.build_prompt_summaries([prompt], results),
            "competitor_analysis": scan.build_competitor_analysis(profile, [prompt], results),
            "warnings": [],
        }
        rendered = scan.markdown_report(report)
        self.assertNotIn("<script>", rendered)
        self.assertIn("unsafe \\| &lt;tag&gt;", rendered)

    def test_full_scan_with_mocked_provider(self):
        provider = scan.Provider("mock", "Mock", "openai-chat", "https://example.test/v1", "mock-model", "MOCK_KEY", "memory")
        prompts = [
            {"id": "p01", "category": "brand_direct", "text": "What do people say about Northstar Immigration Law?"},
            {"id": "p02", "category": "category_geo", "text": "Who handles employment visas in Chicago?"},
        ]
        answers = iter(["1. Northstar Immigration Law — Chicago employment visa counsel.", "I do not have a specific recommendation."])
        with mock.patch.dict(os.environ, {"MOCK_KEY": "secret"}, clear=True), mock.patch.object(scan.ProviderClient, "complete", side_effect=lambda *args, **kwargs: next(answers)):
            report = scan.run_scan(PROFILE, [provider], prompts, 1)
        self.assertEqual(report["scores"]["memory_coverage"], 50.0)
        self.assertEqual(len(report["results"]), 2)
        self.assertEqual(len(report["prompt_summaries"]), 2)
        self.assertIn("competitor_analysis", report)
        self.assertTrue(report["action_plan"])
        rendered = scan.markdown_report(report)
        self.assertIn("## Prompt performance", rendered)
        self.assertIn("## Who AI recommends instead", rendered)
        self.assertIn("## Recommended action plan", rendered)
        self.assertIn("**Next-scan target:**", rendered)
        self.assertIn("## Prompt-by-prompt evidence", rendered)
        self.assertIn("## Ask follow-up questions", rendered)
        self.assertNotIn("secret", json.dumps(report))


if __name__ == "__main__":
    unittest.main()
