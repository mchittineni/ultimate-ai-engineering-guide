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

**Short answer:** Elo rating systems benchmark LLMs through randomized pairwise head-to-head comparisons, updating numerical skill ratings ($R_A, R_B$) sequentially after each match from expected win probabilities—though because online Elo depends on match order, LMSYS Chatbot Arena switched from online Elo to a Bradley-Terry model in December 2023 to fit all matches jointly for more stable ratings and tighter confidence intervals.

## Detail

Standard benchmark datasets (MMLU, GSM8K) suffer from data contamination (models trained on test sets). Pairwise human-preference ratings evaluate models directly on blind head-to-head battles.

### Mathematical Formulation (Online Elo)

Given Model A rating $R_A$ and Model B rating $R_B$, expected win probability $E_A$ is:

$$E_A = \frac{1}{1 + 10^{(R_B - R_A) / 400}}$$

After a match result $S_A \in \{1.0 \text{ (Win)}, 0.5 \text{ (Tie)}, 0.0 \text{ (Loss)}\}$, the rating is updated:

$$R_A' = R_A + K \cdot (S_A - E_A)$$

Where $K$ is the update sensitivity factor (standard $K = 32$).

```text
Model A (Rating 1500) vs Model B (Rating 1500)
  ├── Expected Win Prob: 50% vs 50%
  └── Model A Wins ──► R_A increases to 1516 | R_B drops to 1484
```

### Online Elo vs. Bradley-Terry (Chatbot Arena)

Online Elo updates ratings one match at a time, so the final rating depends on the **order of matches**—later outcomes carry more weight under a constant $K$, and shuffling the same battle log produces different scores.

In **December 2023**, LMSYS Chatbot Arena moved from online Elo to a **Bradley-Terry** model ([LMSYS: transition from online Elo to Bradley-Terry](https://lmsys.org/blog/2023-12-07-leaderboard/)). Bradley-Terry models the same logistic win probability between pairs, but estimates all ratings **jointly via maximum likelihood** over the entire dataset of battles. Fitting all matches together eliminates match-order dependence, produces more stable leaderboard rankings, and yields better-calibrated confidence intervals (via bootstrap resampling) while keeping scores on the familiar Elo scale.

## Example

Python online Elo rating calculation implementation:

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

- Explain why online Elo is sensitive to match ordering and why LMSYS Chatbot Arena replaced it with a Bradley-Terry model in December 2023 (fitting all battles jointly for stable ratings and tighter confidence intervals).
- Note when online Elo is still useful (streaming environments where model skill drifts over time) versus when joint Bradley-Terry MLE is preferable (static model checkpoints compared across a fixed or growing battle log).

<!-- RELATED:START -->

## Related Concepts

- (`#175`): [What is human evaluation (RLHF human rating) and how do you design annotation rubrics?](../evaluation-and-testing/what-is-human-evaluation-rlhf-human-rating-and-how-do-you-design-annotation-rubrics.md)
- (`#177`): [How to mitigate Verbosity Bias and Position Bias in LLM-as-a-Judge evaluations?](../evaluation-and-testing/how-to-mitigate-verbosity-bias-and-position-bias-in-llm-as-a-judge-evaluations.md)
- (`#192`): [How to structure an AI portfolio project to catch the eye of hiring managers?](../interview-experience/how-to-structure-an-ai-portfolio-project-to-catch-the-eye-of-hiring-managers.md)

<!-- RELATED:END -->

---

[⬅ Back to Evaluation and Testing](./README.md) · [All topics](../README.md)
