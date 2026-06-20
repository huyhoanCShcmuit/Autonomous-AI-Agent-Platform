import os

import requests

from core.llm_runtime.retry_policy import retry_with_backoff


def call_openai(model, prompt, max_retries, base_delay):
    api_key = os.getenv("OPENAI_API_KEY")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
    url = "https://api.openai.com/v1/chat/completions"
    response = retry_with_backoff(
        lambda: requests.post(url, headers=headers, json=body, timeout=120),
        max_retries=max_retries,
        base_delay=base_delay,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def call_anthropic(model, prompt, max_retries, base_delay):
    api_key = os.getenv("ANTHROPIC_API_KEY")
    headers = {"x-api-key": api_key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"}
    body = {"model": model, "max_tokens": 4000, "messages": [{"role": "user", "content": prompt}]}
    url = "https://api.anthropic.com/v1/messages"
    response = retry_with_backoff(
        lambda: requests.post(url, headers=headers, json=body, timeout=120),
        max_retries=max_retries,
        base_delay=base_delay,
    )
    response.raise_for_status()
    return response.json()["content"][0]["text"]


def call_deepseek(model, prompt, max_retries, base_delay):
    api_key = os.getenv("DEEPSEEK_API_KEY")
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
    url = "https://api.deepseek.com/v1/chat/completions"
    response = retry_with_backoff(
        lambda: requests.post(url, headers=headers, json=body, timeout=120),
        max_retries=max_retries,
        base_delay=base_delay,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]
