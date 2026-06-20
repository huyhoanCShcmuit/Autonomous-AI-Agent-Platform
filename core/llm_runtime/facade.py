import os

from config.env import load_env_file
from core.llm_runtime.providers import call_anthropic, call_deepseek, call_openai
from core.llm_runtime.telemetry import log_token_usage


class MockResponse:
    def __init__(self, text):
        self.text = text


def get_api_key():
    load_env_file(".env")
    env_model = os.getenv("GEMINI_MODEL_NAME")
    if env_model:
        if "gpt-" in env_model or env_model.startswith("o1") or env_model.startswith("o3-"):
            if not os.getenv("OPENAI_API_KEY"):
                raise ValueError("Thiếu API key của OpenAI (OPENAI_API_KEY) trong file .env.")
            return "dummy-key"
        if "claude-" in env_model:
            if not os.getenv("ANTHROPIC_API_KEY"):
                raise ValueError("Thiếu API key của Anthropic (ANTHROPIC_API_KEY) trong file .env.")
            return "dummy-key"
        if "deepseek-" in env_model:
            if not os.getenv("DEEPSEEK_API_KEY"):
                raise ValueError("Thiếu API key của DeepSeek (DEEPSEEK_API_KEY) trong file .env.")
            return "dummy-key"
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("Thiếu API key. Hãy copy .env.example thành .env và set GEMINI_API_KEY.")
    return api_key


def extract_prompt(contents):
    if isinstance(contents, str):
        return contents
    if isinstance(contents, list):
        parts = []
        for item in contents:
            if isinstance(item, str):
                parts.append(item)
            elif hasattr(item, "text"):
                parts.append(item.text)
            elif isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            else:
                parts.append(str(item))
        return "\n".join(parts)
    return str(contents)


def _resolve_model(task_type):
    env_model = os.getenv("GEMINI_MODEL_NAME")
    if env_model:
        return env_model
    if task_type == "cheap":
        return "gemini-1.5-flash"
    if task_type == "premium":
        return "gemini-2.5-pro"
    return "gemini-2.5-flash"


def _pricing(task_type):
    if task_type == "cheap":
        return 0.075 / 1000000, 0.30 / 1000000
    if task_type == "premium":
        return 1.25 / 1000000, 5.00 / 1000000
    return 0.15 / 1000000, 0.60 / 1000000


def generate_content_with_retry(genai_client, *args, **kwargs):
    max_retries = kwargs.pop("max_retries", 5)
    base_delay = kwargs.pop("base_delay", 4.0)
    task_type = kwargs.pop("task_type", "medium")
    task_name = kwargs.pop("task_name", "Unnamed Task")

    model = _resolve_model(task_type)
    kwargs["model"] = model
    prompt = extract_prompt(kwargs.get("contents", ""))
    input_tokens = (len(prompt) // 3) + 50
    output_tokens_mock = 800
    rate_in, rate_out = _pricing(task_type)
    is_external = any(m in model for m in ["gpt-", "claude-", "deepseek-"]) or model.startswith("o1") or model.startswith("o3-")

    text = ""
    response = None
    if is_external:
        load_env_file(".env")
        if "gpt-" in model or model.startswith("o1") or model.startswith("o3-"):
            text = call_openai(model, prompt, max_retries, base_delay)
        elif "claude-" in model:
            text = call_anthropic(model, prompt, max_retries, base_delay)
        elif "deepseek-" in model:
            text = call_deepseek(model, prompt, max_retries, base_delay)
        response = MockResponse(text)
    else:
        for attempt in range(max_retries):
            try:
                response = genai_client.models.generate_content(*args, **kwargs)
                text = response.text
                break
            except Exception as exc:
                if attempt < max_retries - 1 and any(err in str(exc) for err in ["503", "429", "Unavailable", "Quota"]):
                    import time

                    time.sleep(base_delay * (2 ** attempt))
                    continue
                raise

    output_tokens = (len(text) // 3) + 20 if text else output_tokens_mock
    cost = (input_tokens * rate_in) + (output_tokens * rate_out)
    log_token_usage(task_name, model, input_tokens, output_tokens, cost)
    return response if response else MockResponse(text)
