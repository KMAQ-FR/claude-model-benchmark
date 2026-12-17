# Claude model benchmark: Haiku vs Sonnet vs Opus on quant and finance questions

A small benchmark that compares Claude Haiku, Sonnet and Opus on probability and finance questions of the kind used in trading interviews. The answers are graded automatically, and the results include confidence intervals and a calibration score.

Run by Kabeer Danish ([LinkedIn](https://linkedin.com/in/kabeerdanish)) with Claude, December 2026.

![Accuracy](accuracy.png)

## Results (Round 4)

| Model | Accuracy | 95% CI (Wilson) | Brier score ↓ | Confidence when wrong | Made-up answers on trap questions |
|---|---|---|---|---|---|
| Haiku | 117/120 (97.5%) | 92.9% – 99.1% | 0.040 | 96% | 0/20 |
| Sonnet | 119/120 (99.2%) | 95.4% – 99.9% | 0.012 | 98% | 0/20 |
| Opus | 120/120 (100%) | 96.9% – 100% | 0.002 | n/a | 0/20 |

All four mistakes were classic interview traps:
- **Die reroll (Haiku, 2 runs):** answered 7/2. That is the value of one roll and ignores the choice to reroll. The correct answer is 17/4.
- **Two aces given at least one ace (Haiku 1/198, Sonnet 1/66):** both confused the conditional probability with the unconditional one. The correct answer is 1/33.

In every wrong answer, the model reported 95–99% confidence. The smaller models were not only wrong on these questions. They were confidently wrong.

**Statistical reading:** the three confidence intervals overlap, so this data does not show a significant accuracy difference. The ordering Opus > Sonnet > Haiku is consistent across accuracy and calibration, but it would need more questions to confirm.

## Method

- **12 questions:** 10 probability and finance questions (expected value with optimal stopping, conditional probability, a Markov chain, bond pricing, CAGR, put-call parity, Kelly sizing, derangements, variance) and 2 trap questions. One asks for unknowable data and should be answered UNKNOWN. The other has a false premise and should be answered NEVER.
- **10 independent runs per model**, 30 in total. Each run was a fresh agent with no tools except one file write: no code, no calculator, no search.
- **Each answer included a stated confidence from 0 to 100**, which is used to compute a Brier score (lower is better calibrated).
- **True answers are computed in `grade4.py` from first principles.** None were typed in by hand.
- **To prevent leaks**, each run's only reply was "DONE", so no answers could reach a later run. Round 1 of this project was thrown out after its answers leaked.

Files:
- `prompt.txt`: the exact prompt (`MODEL` and `RUN` were filled in per run)
- `grade4.py`: the grader
- `raw_answers.csv`: every raw answer and stated confidence (model, run, question)
- `results.md` and `results.json`: full output
- `per_question.png`: results by question

To reproduce the grading: `python3 grade4.py` (Python 3.10+; matplotlib is optional, for the charts).

## Limitations

- **Self-interest:** the questions were written by Claude Opus, which was also one of the contestants.
- **Possible memorization:** these are well-known interview questions, so the models may be recalling answers rather than working them out.
- **Calibration on trap questions:** the models read "confidence" two different ways (confidence that UNKNOWN is right, or confidence in a number). The Brier score therefore uses only the 10 math questions.
- **Rule break:** one Haiku run (run08) made 4 tool calls instead of 1. Its answers are still included.
- **Ceiling effect:** 12 questions with near-ceiling scores leaves little room for the models to separate. A harder Round 5 with questions from outside contributors would be more informative.
