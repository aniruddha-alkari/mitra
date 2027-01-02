"""The selectable models and their providers. Free models only."""

DEFAULT_MODEL = "openai/gpt-oss-20b"

MODELS = {
    DEFAULT_MODEL: "groq",
    "openai/gpt-oss-120b": "groq",
    "qwen/qwen3.8-27b": "groq",
    "gemini-3.5-flash-lite": "gemini",
    "gemini-3.1-flash-lite": "gemini",
    "gemini-3.8-flash": "gemini",
}
