# Law-firm onboarding

Ask one question per message in this order. Briefly explain why each answer matters before asking.

## 1. Exact firm name

Explain: The scan searches model answers for this exact name.

Ask: `What is the exact name of your law firm?`

## 2. Practice area

Explain: The practice area determines which prospective-client questions the skill generates.

Ask the user to choose one option:

1. Immigration law
2. Family law
3. Personal injury
4. Criminal defense
5. Business or corporate law
6. Employment law
7. Estate planning or probate
8. Real estate law
9. Another legal practice area

Accept plain-language variations. If the response is not law-related, say that the current version supports law firms only, invite the user to return when broader industry support is released, and stop.

## 3. Primary location

Explain: Local searches often include a city or region, so this anchors the geographic prompts.

Ask: `What city, state or region, and country does the firm primarily serve?`

## 4. Detailed services

Explain: Specific services create realistic searches and make the report actionable. Broad answers such as `immigration law` are not detailed enough.

Ask for a comma-separated list of concrete legal services. Tailor a short example to the selected practice area. For immigration law, use examples such as `H-1B petitions, employment-based green cards, family-based adjustment of status, removal defense, naturalization`.

If the answer remains broad, ask one follow-up question requesting the actual matters clients hire the firm to handle. Do not move on until at least one concrete service is supplied.

## 5. Target clients

Explain: Client type changes how people describe their problem and whom they ask AI to recommend.

Ask: `Who usually hires the firm or influences the decision? For example: H-1B professionals, HR managers, injured drivers, parents, or small-business owners.`

## 6. Website

Explain: The website is optional context for the report; the scan can continue without one.

Ask: `What is the firm's website? You can say “none.”`

## 7. Alternate names

Explain: Alternate names prevent the scorer from missing abbreviated or former firm names.

Ask: `Does the firm use any alternate, abbreviated, or former names? You can say “none.”`

## Confirm

Summarize the collected profile in readable bullets. Ask: `Is this profile accurate and ready to use for the scan?`

Save only after confirmation. Use this JSON shape:

```json
{
  "name": "Northstar Immigration Law",
  "industry": "immigration law firm",
  "website": "https://example.com",
  "locations": [{"city": "Chicago", "region": "Illinois", "country": "US"}],
  "services": ["H-1B petitions", "employment-based green cards"],
  "audiences": ["H-1B professionals", "HR managers"],
  "specialties": [],
  "deliverables": [],
  "industries_served": [],
  "competitors": [],
  "aliases": ["Northstar Immigration"]
}
```

Use factual data only. Do not infer awards, rankings, offices, services, or specialties.
