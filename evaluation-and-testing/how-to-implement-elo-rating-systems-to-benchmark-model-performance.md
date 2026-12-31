---
title: "How to implement Elo rating systems to benchmark model performance?"
id: 179
category: "Evaluation and Testing"
difficulty: "Advanced"
tags:
  - ai-engineering
  - evaluation-and-testing
  - interview-questions
---

# How to implement Elo rating systems to benchmark model performance?

**Short answer:** Elo rating systems benchmark LLMs by conducting thousands of randomized pairwise head-to-head comparisons and updating numerical model skill ratings ($R_A, R_B$) after each match from expected win probabilities. LMSYS Chatbot Arena used online Elo this way at first, then switched to a Bradley-Terry model in December 2023 for more stable ratings and confidence intervals ([LMSYS leaderboard update](https://lmsys.org/blog/2023-12-07-leaderboard/)).

## Detail

Standard benchmark datasets (MMLU, GSM8K) suffer from data contamination (models trained on test sets). Pairwise Elo ratings evaluate live human preference dynamically.

### Mathematical Formulation

Given Model A rating $R_A$ and Model B rating $R_B$, expected win probability $E_A$ is:

$$E_A = \frac{1}{1 + 10^{(R_B - R_A) / 400}}$$

After a match result $S_A \in \{1.0 \text{ (Win)}, 0.5 \text{ (Tie)}, 0.0 \text{ (Loss)}\}$, rating is updated:

$$R_A' = R_A + K \cdot (S_A - E_A)$$

Where $K$ is the update sensitivity factor (standard $K = 32$).

```text
Model A (Rating 1500) vs Model B (Rating 1500)
  ├── Expected Win Prob: 50% vs 50%
  └── Model A Wins ──► R_A increases to 1516 | R_B drops to 1484
```

## Example

Python Elo rating calculation implementation:

```python
def update_elo_ratings(r_a: float, r_b: float, outcome: float, k: float = 32.0) -> tuple[float, float]:
    # outcome: 1.0 if Model A wins, 0.5 if tie, 0.0 if Model B wins
    e_a = 1.0 / (1.0 + 10.0 ** ((r_b - r_a) / 400.0))
    e_b = 1.0 / (1.0 + 10.0 ** ((r_a - r_b) / 400.0))

    new_r_a = r_a + k * (outcome - e_a)
    new_r_b = r_b + k * ((1.0 - outcome) - e_b)
    return round(new_r_a, 1), round(new_r_b, 1)

print("Elo Update after Model A Win:", update_elo_ratings(r_a=1500, r_b=1500, outcome=1.0))
```

## Interview tips

- Discuss LMSYS Chatbot Arena as the industry standard benchmark for human preference evaluation, and say that since December 2023 it fits a Bradley-Terry model instead of updating online Elo after each match: online Elo depends on match order, while Bradley-Terry fits all matches jointly and gives more stable ratings and confidence intervals ([LMSYS: Transition from Online Elo to Bradley-Terry](https://lmsys.org/blog/2023-12-07-leaderboard/)).
- Keep the Elo formula for the online update, and explain that Bradley-Terry maximum likelihood estimation is the joint alternative used to rank models and estimate confidence intervals.

<!-- RELATED:START -->

## Related Concepts

- (`#175`): [What is human evaluation (RLHF human rating) and how do you design annotation rubrics?](../evaluation-and-testing/what-is-human-evaluation-rlhf-human-rating-and-how-do-you-design-annotation-rubrics.md)
- (`#177`): [How to mitigate Verbosity Bias and Position Bias in LLM-as-a-Judge evaluations?](../evaluation-and-testing/how-to-mitigate-verbosity-bias-and-position-bias-in-llm-as-a-judge-evaluations.md)
- (`#192`): [How to structure an AI portfolio project to catch the eye of hiring managers?](../interview-experience/how-to-structure-an-ai-portfolio-project-to-catch-the-eye-of-hiring-managers.md)

<!-- RELATED:END -->

---

[⬅ Back to Evaluation and Testing](./README.md) · [All topics](../README.md)
