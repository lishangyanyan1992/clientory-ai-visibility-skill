# Provider setup

One configured provider is sufficient. Built-in providers use web search by default for scan questions.

Never ask the user to paste a key into chat. Have them create the key in the provider dashboard, then enter it privately in their own terminal with the skill's hidden-input setup command.

## Recommended setup experience

1. Ask which provider the user wants.
2. Give them that provider's official key link.
3. Tell them to run the corresponding command in a local terminal. The key prompt is hidden and saves the key in `~/.config/clientory/credentials.env` with user-only permissions.
4. Run `providers` again to verify only the status, never the value.

| Provider | Create a key | Setup command | Default model | Search |
|---|---|---|---|---|
| OpenAI | [OpenAI API keys](https://platform.openai.com/api-keys) | `configure-key openai` | `gpt-4.1-mini` | OpenAI web search |
| Anthropic | [Claude Console keys](https://platform.claude.com/settings/keys) | `configure-key anthropic` | `claude-sonnet-4-6` | Claude web search |
| Gemini | [Google AI Studio keys](https://aistudio.google.com/app/apikey) | `configure-key gemini` | `gemini-3.5-flash` | Google Search |
| xAI | [xAI Console](https://console.x.ai/) | `configure-key xai` | `grok-4.3` | xAI web search |
| Perplexity | [Perplexity API settings](https://www.perplexity.ai/settings/api) | `configure-key perplexity` | `sonar` | Native web search |
| OpenRouter | [OpenRouter keys](https://openrouter.ai/settings/keys) | `configure-key openrouter` | `openai/gpt-4.1-mini` | OpenRouter web search |

Resolve `SKILL_DIR`, then substitute the chosen provider:

```bash
python3 "$SKILL_DIR/scripts/clientory_scan.py" configure-key openai
```

Users who prefer environment variables may set `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `XAI_API_KEY`, `PERPLEXITY_API_KEY`, or `OPENROUTER_API_KEY` before launching their agent. Environment variables override the private credentials file.

Optional model overrides are `OPENAI_MODEL`, `ANTHROPIC_MODEL`, `GEMINI_MODEL`, `XAI_MODEL`, `PERPLEXITY_MODEL`, and `OPENROUTER_MODEL`.

## Invalid or expired key

If the provider returns HTTP 401 or 403, stop. Tell the user:

> The saved key was rejected by the provider. Create a new key using the link above, rerun the setup command to replace it, and then restart the scan.

Do not retry, analyze the key, show the provider response, or create a partial report.

## Custom OpenAI-compatible provider

Create a JSON file containing public connection metadata. Store only the environment-variable name, never the key itself.

```json
{
  "providers": [
    {
      "id": "my-provider",
      "name": "My Provider",
      "protocol": "openai-chat",
      "base_url": "https://api.example.com/v1",
      "model": "example-model",
      "api_key_env": "MY_PROVIDER_API_KEY",
      "mode": "web"
    }
  ]
}
```

Allowed protocols are `openai-chat`, `openai-responses`, `anthropic`, and `gemini`. Allowed modes are `web` and `memory`. For a custom provider, `web` means that endpoint grounds responses itself; the runner does not assume an undocumented search-tool schema.
