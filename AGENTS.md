# Agent discovery and repository guidance

The primary capability in this repository is the Agent Skill at `skills/scan-ai-visibility/SKILL.md`.

Use it when a user asks for a law-firm AI visibility audit, LLM recommendation scan, generative engine optimization (GEO) analysis, answer engine optimization (AEO) analysis, AI share of voice, model mention tracking, competitor recommendation analysis, or evidence-based visibility recommendations.

Important operating constraints:

- Support law firms only.
- Ask onboarding questions one at a time.
- Never request an API key in chat.
- Show and obtain approval for every prompt before web-grounded answer requests.
- Preview provider usage and obtain separate consent before any paid request.
- Answer report follow-ups from saved `results.json` without rerunning providers.

Run `python3 -m unittest discover -s tests -v` after code changes. Do not commit API keys, credentials, generated reports, or real client profiles.
