---
title: "How do you implement fallback routing and rate limiting for LLM APIs?"
id: 37
category: "LLMOps and Production AI"
difficulty: "Intermediate"
tags:
  - ai-engineering
  - llmops-and-production-ai
  - interview-questions
---

# How do you implement fallback routing and rate limiting for LLM APIs?

**Short answer:** Production LLM applications protect reliability using proxy routers (e.g. LiteLLM, Portkey) that implement token-bucket rate limiting to prevent HTTP 429 quota errors, alongside cascading fallback routing that automatically fails over across models or providers (e.g. Primary OpenAI GPT-4o $\rightarrow$ Fallback Anthropic Claude 3.5 Sonnet $\rightarrow$ Self-hosted vLLM Llama 3) upon errors or high latency timeouts.

## Detail

Third-party LLM providers frequently suffer rate limits (TPM - Tokens Per Minute, RPM - Requests Per Minute) and temporary service outages.

### Resilience Architecture

```text
                                  ┌──► Provider 1 (OpenAI GPT-4o) [Rate Limit Check]
                                  │      │ (HTTP 429 / 5xx Error)
[User App] ──► [LLM Proxy Router] ┼──────┼──► Fallback Provider 2 (Claude 3.5 Sonnet)
                                  │      │ (Timeout)
                                  └──► Fallback Provider 3 (Self-Hosted vLLM)
```

### Key Strategies

1. **Token Bucket Rate Limiting:** Track consumed tokens per user/tenant per minute to smooth out traffic spikes before calling upstream provider APIs.
2. **Exponential Backoff & Jitter:** Automatically retry transient network failures (HTTP 500, 502, 503) with random jitter to prevent thundering herd problems.
3. **Model Fallback Chain:** Define prioritized provider fallback chains matching capabilities (e.g., matching tool calling support).

## Example

Cascading fallback across providers. Note the two-level structure that gets probed: retry the _same_ provider with backoff for transient faults, and only cascade to the _next_ provider once that budget is spent — a bare `for provider in providers` loop skips straight to the fallback and wastes the primary's capacity:

```python
import random
import time


def call_provider(provider: str, prompt: str) -> str:
    if provider == "primary_openai":
        raise RuntimeError("HTTP 429 Rate Limit Exceeded")
    return f"Response from {provider}"


def call_llm_with_fallback(prompt: str, providers: list[str], attempts_per_provider: int = 3) -> str:
    for provider in providers:
        for attempt in range(attempts_per_provider):
            try:
                return call_provider(provider, prompt)
            except RuntimeError as exc:
                # Exponential backoff with full jitter, so a fleet of clients
                # does not retry in lockstep and re-create the spike.
                if attempt < attempts_per_provider - 1:
                    backoff = random.uniform(0, 2**attempt * 0.5)
                    print(f"{provider} attempt {attempt + 1} failed ({exc}); sleeping {backoff:.2f}s")
                    time.sleep(backoff)
                else:
                    print(f"{provider} exhausted {attempts_per_provider} attempts; cascading...")
    raise RuntimeError("All LLM provider fallbacks exhausted.")

result = call_llm_with_fallback("Hello", ["primary_openai", "fallback_anthropic", "self_hosted_vllm"])
print("Result:", result)
```

## Interview tips

- Discuss why naive provider fallbacks can break structured output or tool-calling schemas if fallback models don't support identical JSON schemas.
- Mention cost implications: falling back from a cheaper mini model to a premier model can unexpectedly increase API billing if not monitored.

<!-- RELATED:START -->

## Related Concepts

- [[How do you design a multi-tenant LLM gateway with rate limits?]] (`#79`): [How do you design a multi-tenant LLM gateway with rate limits?](../ai-system-design/how-do-you-design-a-multi-tenant-llm-gateway-with-rate-limits.md)
- [[What is graceful degradation in AI services when model providers experience downtime?]] (`#155`): [What is graceful degradation in AI services when model providers experience downtime?](../ai-system-design/what-is-graceful-degradation-in-ai-services-when-model-providers-experience-downtime.md)
- [[What is fallback configuration when primary LLM providers return 5xx errors?]] (`#165`): [What is fallback configuration when primary LLM providers return 5xx errors?](../llmops-and-production-ai/what-is-fallback-configuration-when-primary-llm-providers-return-5xx-errors.md)

<!-- RELATED:END -->

---

[⬅ Back to LLMOps and Production AI](./README.md) · [All topics](../README.md)
