# PhishGuard — Theory & Algorithms

This document explains the theoretical background and architectural choices behind PhishGuard: the ML models, feature extraction, evaluation, and how the components interact.

## 1. Problem Statement

Detect whether a given short text (URL, email snippet, or message) is phishing (malicious) or safe. This is a binary classification problem where:
- Label 0 = Safe
- Label 1 = Phishing

Challenges: short inputs, obfuscated URLs, limited labeled data, and high cost of false negatives.

## 2. Feature Extraction — TF‑IDF on Character n‑grams

Rationale:
- URLs and short text often contain subtle character patterns (typosquatting, subdomains, token patterns) that word-based models miss.
- Character n‑grams capture substrings, prefixes/suffixes, and unusual token combinations that indicate phishing.

Implementation details used in `model.py`:
- TF‑IDF Vectorizer with `analyzer="char_wb"` and `ngram_range=(3,4)`.
- `max_features=5000` to constrain dimensionality and avoid overfitting on a small dataset.

Why `char_wb`?
- The `char_wb` analyzer builds n‑grams inside word boundaries (padding words), which reduces noise from crossing word boundaries while still capturing internal character patterns.

## 3. Models Implemented (8 Algorithms)

Brief theoretical notes and when they work well:

- Logistic Regression: linear model, fast, provides calibrated probabilities (with solver and max_iter tuned). Good baseline for high-dimensional sparse features.

- Decision Tree: non-linear, interpretable; prone to overfitting on small datasets. Use shallow depth as a regularizer.

- Random Forest: ensemble of decision trees; reduces variance and often improves robustness.

- SVM (linear kernel): effective in high-dimensional spaces; `probability=True` enables confidence estimates (via Platt scaling) at extra cost.

- Multinomial Naive Bayes: strong baseline for text classification; assumes conditional independence and models token counts probabilistically.

- K‑Nearest Neighbors (KNN): lazy learner that classifies by neighborhood; can work with TF‑IDF but scales poorly with large datasets.

- AdaBoost: boosting that combines weak learners (usually decision stumps) to reduce bias.

- Extra Trees (Extremely Randomized Trees): like Random Forest but with more randomization, sometimes improving generalization.

## 4. Training, Cross‑Validation & Evaluation

- Dataset split: stratified train/test (80/20) to preserve class ratios.
- Cross-validation: stratified 5‑fold CV on training data to estimate generalization performance reliably.
- Metrics recorded per model:
  - Accuracy — overall correctness
  - Precision — fraction of predicted positives that are correct
  - Recall — fraction of actual positives that are detected
  - F1 score — harmonic mean of precision and recall (better for imbalanced sets)
  - Confusion matrix — breakdown of true/false positives/negatives

Model selection uses a combined score: (F1 + Accuracy) / 2. This balances global correctness and the precision/recall tradeoff.

## 5. Input Type Detection and Handling

`app.py` contains heuristics to detect input types before prediction:
- URL pattern (starts with http/https or `www.`) → treat as URL
- Email address regex → returns a special `Cannot Determine` response because an address alone is insufficient
- Simple keyword heuristics for email content vs. generic message

Why special-case email addresses?
- A bare email address lacks context (no message body or URL) so a reliable prediction is not possible; returning `-1` with a helpful message avoids misleading results.

## 6. System Architecture

Components and responsibilities:

- Frontend (`frontend/`): static UI that collects user input, performs client-side validation (min 3, max 2000 chars), and calls the Java backend `POST /check`.
- Java Backend (`backend/`): validates input via `CheckRequest` DTO, forwards `{ "text": ... }` to Python ML `/predict`, handles error cases and returns standardized JSON.
- ML Service (`ml_model/app.py`): loads saved model artifacts (`phish_model.pkl`, `vectorizer.pkl`, `model_info.pkl`) and responds to `/predict`, `/health`, `/model-info`.

Communication:
- Frontend → Java: POST http://localhost:8080/check
- Java → Python: POST http://localhost:5000/predict

Timeouts and resiliency:
- `RestTemplateConfig` sets connection and read timeouts to avoid long waits if the ML service is down.
- `PhishService` catches `ResourceAccessException` and returns a structured error with `prediction=-1`.

## 7. Limitations & Risks

- Dataset: current inline dataset in `model.py` is small and synthetic — results are not production-grade.
- False negatives (missed phishing) are dangerous; model must err on the side of caution for real deployments.
- Adversarial examples: phishers can intentionally craft inputs to evade character n‑gram models.
- Privacy: sending full email content to the ML backend must be governed by privacy policies if processing real user data.

## 8. Deployment Considerations

- For production:
  - Replace inline dataset with a properly labeled, sizable dataset.
  - Retrain and version models; store artifacts in a durable registry (S3, artifact store).
  - Serve ML model with a production-ready server (Gunicorn/Uvicorn), set sensible concurrency and resource limits.
  - Secure communications: use HTTPS and authentication between frontend, backend, and ML service.
  - Add monitoring (latency, error rates) and logging for model predictions.

## 9. Suggested Improvements

- Use pre‑trained embeddings or transformer encoders (fine-tuned) for better semantic understanding of emails and text.
- Expand dataset with real phishing examples and benign samples; use data augmentation for URL obfuscations.
- Add calibration and threshold tuning to convert probabilities into operational alerts.
- Implement adversarial training and continuous model evaluation to detect concept drift.

## 10. References

- Jurafsky & Martin — Speech and Language Processing (for text processing fundamentals)
- scikit-learn documentation — TF‑IDF, classifier APIs, cross‑validation
- Research on phishing detection using character n‑grams and URL features

---

This file aims to help team members and reviewers quickly understand the ML choices and system design. Ask if you want a shortened version for slides or a version with figures/diagrams added.
