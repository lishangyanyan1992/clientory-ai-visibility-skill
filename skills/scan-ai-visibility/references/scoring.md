# Scoring

Clientory's composite AI Visibility Score is deterministic and ranges from 0 to 100.

## Mention detection

A response counts as a mention when it contains the exact firm name, an exact configured alias, or at least two significant words from the firm name. Generic legal suffixes and terms such as `law`, `group`, `LLC`, and `firm` do not count as significant words.

## Mention quality

Each mentioned response receives one point for each signal:

1. The firm is in the top three list positions.
2. The mention includes a meaningful description.
3. The mention includes the target city.
4. The mention includes a service term from the prompt.

Quality labels are: 0 `Bare mention`, 1 `Described`, 2–3 `Highlighted`, and 4 `Strongly recommended`.

## Composite score

- Coverage is the mean of memory and web coverage when both modes exist; otherwise it is the available mode's coverage.
- Quality is the average mention-quality score multiplied by 25.
- Total score is `round(0.70 × coverage + 0.30 × normalized quality)`.

Provider and mode denominators include failed requests, which prevents transient failures from inflating visibility. Failures remain explicit in the JSON report.

If every provider request fails, the scan is marked incomplete and no visibility score is produced. Resolve the provider errors before interpreting visibility.
