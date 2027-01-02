# Step 16: Model selector
## Models (one list in backend/)
- Groq: openai/gpt-oss-20b (default)
- Gemini: gemini-3.5-flash-lite, gemini-3.1-flash-lite, gemini-3.8-flash
- Free API keys and free models only. Never add a paid model.

## Backend
- Use the model saved in the session.
- Gemini: use the openai library with base_url
  https://generativelanguage.googleapis.com/v1beta/openai/
  and reasoning_effort "low". Key: GEMINI_API_KEY.
- Add packages to requirements.txt.

## Database and API
- Add model column to sessions. Old chats get the default.
- Keep existing chats.
- GET /models
- PATCH settings accepts model, only from the list.

## UI
- Model button inside the input box, left of the gear.
- It shows the selected model.
- Click opens a list above it; tick the selected one.
- Choosing a model saves it at once for this chat.
- Close on outside click or Esc.
- Match the current theme.

## Errors
- Missing key, limit reached or empty reply: clear message.
- Never switch models automatically.

## Tests
Mock both providers.

## Done when
I can chat with all four models and the choice stays after refresh.