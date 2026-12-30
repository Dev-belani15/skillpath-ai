# SkillPath BKT v1 | model card

**Intended use:** choose what to practice next in a low-stakes, six-topic math demo. The model estimates the probability of the next observed answer being correct; a separate, unobserved "mastery" state guides recommendations. Neither value is an exam score, a diagnosis, or a verified measure of what an individual knows. No LLM or network connection is involved in inference.

## What was fitted

Four numerical parameters per topic (initial mastery, learning after an opportunity, guess when unmastered, slip when mastered) and four pooled fallback parameters. Each topic and each learner starts independently. Fit minimizes the negative log likelihood of training sequences, marginalizing over their possible unmastered-to-mastered switch point. At inference, update with Bayes' rule after an answer and then apply the learning transition. On a new/unknown skill the runtime uses pooled parameters; that is transfer, not validation on the new skill.

## Provenance and terms

- [ASSISTments Skill-builder data 2009–2010, official dataset and documentation](https://sites.google.com/site/assistmentsdata/home/2009-2010-assistment-data/skill-builder-data-2009-2010). The provider identified duplicate records in an earlier version. We used **only the provider-linked corrected, one-row-per-student-problem release**.
- [Corrected CSV download page](https://drive.google.com/file/d/1NNXHFRxcArrU0ZJSb9BIL56vmUt5FhlE/view). Input SHA-256: `162ef8d2d28bcbfea6591a282994062bd8d5eaa00636544292a0d268dca6e5da`.
- The source page requests the precise dataset URL and this citation: Feng, M., Heffernan, N.T., & Koedinger, K.R. (2009). *Addressing the assessment challenge in an Intelligent Tutoring System that tutors as it assesses.* User Modeling and User-Adapted Interaction, 19, 243–266. This is a citation for the ASSISTments system, not a paper analyzing this release.
- The public source page does not specify a blanket redistribution or commercial-use license. Do not assume that the app's code license relicenses the data. The original attempt rows, IDs, free-text answers, and student-level predictions are not shipped. Check applicable rights before a new use or redistribution.

## Cohort, split, and checks

There were 346,860 corrected-release rows. Keep only original tutor-mode problems with binary correctness, a learner ID, and a label on the explicit single-domain allow-list in `train.py`; omit hints-as-separate-steps, multi-topic conversion tags, untagged, and out-of-curriculum records. As documented by the provider, an ASSISTments response that uses tutoring is considered incorrect. Retain exactly one observation per eligible corrected release row. The 115,576 attempts are grouped by learner and mapped application topic and sorted by ascending dataset order_id. No answer text, timestamps, demographics, school IDs, or identifiers are model features.

Learners are assigned once by a stable SHA-256 hash to train or test. No learner appears in both. The optimizer, prior, and smoothed per-topic baseline use training answers only. On held-out learners, the model makes each prediction before updating its state with that answer. This is an unseen-learner sequential evaluation, **not** a future school-year or unseen-school test. It is not evaluated on the demo's question bank.

| Held-out next-answer measure | BKT | Constant rate per topic |
|---|---:|---:|
| Log loss (lower is better) | 0.576451 | 0.634512 |
| Brier score (lower) | 0.195116 | 0.221385 |
| Accuracy (0.5 threshold) | 71.73% | 66.46% |
| Calibration error (10 equal-width bins; lower) | 0.019468 | 0.011389 |

Train: **2,484 learners / 91,189 attempts**. Test: **627 different learners / 24,387 attempts**. Metrics are pooled across attempts, not equally weighted by learner. The topic-constant baseline was better on calibration error, although it discriminated correct from incorrect less effectively. The baseline's one constant probability per topic also limits the resolution of its calibration bins. Per-topic results and learned coefficients are in `parameters.json`.

## Limits

Broad app topics merge different source concepts. For example, the "geometry" cluster includes areas and volumes but not every geometry skill; the long-tail labels have little influence. A wrong answer after a hint on the historical platform is not interchangeable with every wrong answer in this demo. The historical tutor also used a three-consecutive-correct assignment stopping rule. Differences in items, question difficulty, hint use, stopping rules, population, and repeated exposure can shift predictions. The model assumes no forgetting and no transfer between topics; its state can become overconfident after long streaks. No subgroup fairness, long-term learning improvement, or real-world intervention claim has been tested. Use teacher/learner judgment for placement or accommodations.

## Reproduce

Inference (`engine.py`) uses only Python's standard library and the bundled artifact. To reproduce **training only**, download the corrected CSV from the provider's link above to a private directory outside the repo, then, from the project root:

```sh
python -m venv .venv-train
# Activate that environment, then:
python -m pip install -r ml/requirements-train.txt
python ml/train.py /private/path/to/corrected.csv --out /tmp/skillpath-retrained.json
python -m unittest ml.test_engine -v
```

Fit environment: CPython 3.12, NumPy 2.3.5, SciPy 1.17.0. No authentication, API key, model download, or network calls are required by the app's recommendation engine. Loss/optimization results on different numerical platforms may differ in the last decimal places.
