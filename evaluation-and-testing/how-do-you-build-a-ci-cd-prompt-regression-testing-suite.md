---
title: "How do you build a CI/CD prompt regression testing suite?"
id: 41
category: "Evaluation and Testing"
difficulty: "Intermediate"
tags:
  - ai-engineering
  - evaluation-and-testing
  - interview-questions
---

# How do you build a CI/CD prompt regression testing suite?

**Short answer:** A CI/CD prompt regression suite automatically executes a golden evaluation dataset through target prompts or RAG pipelines whenever code or system prompts are changed in Git, scoring outputs using deterministic checks (regex, schema validators) and LLM judges, and blocking pull requests that introduce quality regressions.

## Detail

In traditional software, modifying code triggers unit tests. In LLM engineering, modifying a system prompt or updating an embedding model can silently degrade model accuracy across edge cases.

### CI/CD Pipeline Architecture

```text
[PR Opened / Prompt Updated] ──► [GitHub Actions Worker]
                                         │
                   ┌─────────────────────┴─────────────────────┐
                   ▼                                           ▼
       (Run Golden Eval Dataset)                     (Evaluate Responses)
       100 curated domain pairs                       - Schema Validation
                                                      - Ragas / Judge Scoring
                                                               │
                                                               ▼
                                                  [Compare Scores vs Main]
                                                  If Score < Threshold -> Block PR
```

### Key Components

1. **Golden Dataset:** A version-controlled set of 50–200 representative query-answer pairs covering core features and historical edge cases.
2. **Assertion Layer:** Fast deterministic checks (JSON schema validation, prohibited word lists) combined with LLM-as-a-Judge metric scoring.
3. **Threshold Gating:** Failing the build if aggregate faithfulness or accuracy score drops below a baseline threshold (e.g. $> 2\%$ regression).

## Example

Example GitHub Actions workflow snippet executing a custom pytest prompt evaluation suite. The project must register its own `--threshold` option; pytest does not provide this option by default:

```yaml
name: Prompt CI Evaluation

on:
  pull_request:
    paths:
      - 'prompts/**'
      - 'rag/**'

jobs:
  evaluate-prompts:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: python -m pip install pytest pydantic openai
      - name: Run Golden Eval Suite
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: python -m pytest tests/eval_suite.py --threshold=0.90
```

Put the option registration in `tests/conftest.py` so pytest loads it before parsing the command line:

```python
def pytest_addoption(parser):
    parser.addoption("--threshold", type=float, default=0.90)
```

For a runnable, offline example, put this synthetic evaluation in `tests/eval_suite.py`. Replace the example outcomes with scores from your real golden dataset in production.

```python
def test_prompt_quality(pytestconfig):
    threshold = pytestconfig.getoption("--threshold")
    assert 0.0 <= threshold <= 1.0, "Threshold must be in [0, 1]"

    # Synthetic pass/fail outcomes: no model or API key needed.
    outcomes = [True] * 9 + [False]
    accuracy = sum(outcomes) / len(outcomes)
    assert accuracy >= threshold, f"Accuracy {accuracy:.2f} < {threshold:.2f}"
```

With pytest installed, `python -m pytest tests/eval_suite.py --threshold=0.90` passes at 90% accuracy; using `--threshold=0.91` fails. The extra dependencies and API key in the workflow are for a real model evaluator; the local test above does not use them.

## Interview tips

- Discuss managing LLM API costs in CI: caching eval responses for unchanged prompts and running evaluations on lightweight models (GPT-4o-mini / Llama 3 8B).
- Highlight tracking metric drift over time in dashboards (e.g. LangSmith, Phoenix).

<!-- RELATED:START -->

## Related Concepts

- (`#81`): [What is prompt versioning and why is it essential?](../llmops-and-production-ai/what-is-prompt-versioning-and-why-is-it-essential.md)
- (`#166`): [How do you set up automated prompt regression pipelines in GitHub Actions CI/CD?](../llmops-and-production-ai/how-do-you-set-up-automated-prompt-regression-pipelines-in-github-actions-ci-cd.md)
- (`#173`): [What is assertion testing in LLM unit tests?](../evaluation-and-testing/what-is-assertion-testing-in-llm-unit-tests.md)

<!-- RELATED:END -->

---

[⬅ Back to Evaluation and Testing](./README.md) · [All topics](../README.md)
