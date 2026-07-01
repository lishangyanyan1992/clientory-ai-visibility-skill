# Report format

Every completed scan creates:

- `report.md`: Human-readable summary, scores, provider breakdown, prompt evidence, failures, and deterministic recommendations.
- `results.json`: Versioned machine-readable evidence including the normalized profile, prompts, provider metadata, raw answers, mention analyses, failures, and aggregate scores.

The JSON never contains API keys. Provider records contain only the key environment-variable name and a boolean indicating that it was configured.

Important fields:

- `schema_version`: Report contract version.
- `generated_at`: UTC timestamp.
- `providers`: Public provider metadata.
- `prompts`: Generated customer questions with categories.
- `results`: One row per provider and prompt, including raw response, mention analysis, rank, quality signals, and locally extracted ranked entities.
- `scores.memory_coverage`: Ungrounded model coverage.
- `scores.web_coverage`: Web-grounded model coverage.
- `scores.quality_average`: Average quality among mentions.
- `scores.total`: Composite AI Visibility Score.
- `quality_summary`: Mention-quality tiers and top-three, description, city, and service signal rates.
- `prompt_summaries`: Mention count, providers, best rank, average rank, quality, and competitors for every tested prompt.
- `competitor_analysis`: Target share of voice, leading competitor, competitor mention counts, providers, best ranks, and prompt-specific gaps.
- `action_plan`: Prioritized recommendations tied to scan evidence, with concrete actions and measurable next-scan targets.

When every provider request fails, coverage and `scores.total` are `null`; the Markdown report displays `Scan incomplete — no visibility score`.

The Markdown report mirrors the Clientory dashboard structure: overall visibility, provider performance, mention quality, prompt performance, “Who AI recommends instead,” opportunity gaps, a prioritized evidence-based action plan, then prompt-by-prompt evidence with response excerpts. Full responses remain in JSON for follow-up questions.
