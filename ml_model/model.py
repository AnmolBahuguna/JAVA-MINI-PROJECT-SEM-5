# ============================================================
#  model.py  —  PhishGuard ML Training (8 Algorithms)
#
#  IMPROVEMENTS:
#  1. Added 3 new models: Decision Tree, AdaBoost, Extra Trees
#  2. Added cross-validation (5-fold) for more reliable evaluation
#  3. Added confusion matrix for each model
#  4. Added Precision, Recall, F1-score per class
#  5. Best model selected by COMBINED score (F1 + Accuracy)
#  6. Cleaner printed output with clear section headers
#
#  ALGORITHMS (8 total):
#  1. Logistic Regression  — fast linear baseline
#  2. Decision Tree        — single tree, very interpretable
#  3. Random Forest        — ensemble of 100 trees
#  4. SVM                  — excellent for text classification
#  5. Naive Bayes          — probabilistic, great for spam
#  6. KNN                  — k-nearest neighbors (k=3)
#  7. AdaBoost             — boosting ensemble
#  8. Extra Trees          — randomized extra-trees ensemble
#
#  Run: python model.py
# ============================================================

import pickle
import sys
import numpy as np

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from sklearn.linear_model            import LogisticRegression
from sklearn.tree                    import DecisionTreeClassifier
from sklearn.ensemble                import RandomForestClassifier, AdaBoostClassifier, ExtraTreesClassifier
from sklearn.svm                     import SVC
from sklearn.naive_bayes             import MultinomialNB
from sklearn.neighbors               import KNeighborsClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection         import train_test_split, cross_val_score, StratifiedKFold
from sklearn.metrics                 import (
    accuracy_score, f1_score, precision_score, recall_score,
    classification_report, confusion_matrix
)


# ============================================================
#  DATASET
#  Label 0 = Safe  |  Label 1 = Phishing
# ============================================================

def get_dataset():
    """
    Returns training data as list of (text, label) tuples.

    IMPROVEMENT NOTE:
    This inline dataset is fine for a college project.
    For a real system, you'd load from a CSV file like:
        import pandas as pd
        df = pd.read_csv("phishing_dataset.csv")
        return list(zip(df['text'], df['label']))
    """
    data = [
        # ── PHISHING (1) ─────────────────────────────────────
        ("http://paypa1-secure-login.xyz/verify-account",            1),
        ("http://amazon-update-billing.com/login",                   1),
        ("http://secure-bank-alert.net/reset-password",              1),
        ("http://faceb00k-verify.com/confirm-identity",              1),
        ("http://apple-id-suspended.info/unlock-now",                1),
        ("click here to claim your free prize now",                  1),
        ("urgent your account has been compromised verify now",      1),
        ("http://login-update.secure-site.ru/bank",                  1),
        ("win a free iphone just enter your password",               1),
        ("http://netflix-billing-issue.com/update-card",             1),
        ("http://paypal-account-verify.co/signin",                   1),
        ("free gift card click this link now to redeem",             1),
        ("http://google-security-alert.biz/verify-email",            1),
        ("http://microsoft-support-warning.com/fix-now",             1),
        ("http://bank-alert-login.com/user@account/verify",          1),
        ("http://secure-login-verification.xyz/confirm",             1),
        ("congratulations you won click here to claim your reward",  1),
        ("http://dropbox-file-shared.phish.com/view",                1),
        ("verify your identity immediately or lose access now",      1),
        ("http://update.your-paypal.com/login/secure/verify",        1),
        ("http://signin.amazon-account-update.net/verify",           1),
        ("your account will be suspended click here now",            1),
        ("http://password-reset.apple-id.info/reset-now",            1),
        ("http://secure.login-facebook.xyz/checkpoint",              1),
        ("dear user your bank account is blocked click here",        1),
        ("http://wellsfargo-alert.com/login/verify-account",         1),
        ("you have a pending transaction confirm it now",            1),
        ("http://instagram-verify-account.com/confirm",              1),
        ("warning your email account will expire verify now",        1),
        ("http://dhl-delivery-failed.com/reschedule-package",        1),
        ("confirm your account now to avoid suspension",             1),
        ("update your payment details immediately",                  1),
        ("login now to secure your account",                         1),
        ("you have won a lottery click to claim",                    1),
        ("reset your password immediately",                          1),
        ("your account is under review verify now",                  1),
        ("click below to unlock your account",                       1),
        ("urgent action required verify account",                    1),
        ("bank alert login now to secure account",                   1),
        ("limited time offer click now",                             1),
        ("your email will expire click to renew",                    1),
        ("confirm your identity now",                                1),
        ("you have received a suspicious login alert",               1),
        ("http://citibank-fraud-alert.xyz/secure/login",             1),
        ("http://irs-tax-refund-claim.com/refund",                   1),
        ("http://hsbc-verify-account.com/update",                    1),
        ("your paypal is limited click to restore",                  1),
        ("http://fedex-delivery-pending.com/track-package",          1),
        ("account suspended enter details to restore",               1),
        ("http://chase-bank-secure-login.xyz/verify",                1),

        # ── SAFE (0) ─────────────────────────────────────────
        ("https://www.google.com/search?q=python",                   0),
        ("https://www.wikipedia.org/wiki/Machine_learning",          0),
        ("https://github.com/user/my-project",                       0),
        ("https://stackoverflow.com/questions/12345",                0),
        ("https://www.amazon.com/dp/B08N5WRWNW",                     0),
        ("https://mail.google.com/mail/u/0/inbox",                   0),
        ("hello how are you doing today",                            0),
        ("https://www.youtube.com/watch?v=abc123",                   0),
        ("https://docs.spring.io/spring-boot/docs/current",          0),
        ("meeting at 3pm today in conference room B",                0),
        ("https://www.python.org/downloads/",                        0),
        ("https://www.linkedin.com/in/johndoe",                      0),
        ("please review the attached project proposal document",     0),
        ("https://www.reddit.com/r/learnprogramming/",               0),
        ("the weather in new york today is sunny and warm",          0),
        ("https://www.microsoft.com/en-us/windows",                  0),
        ("https://developer.mozilla.org/en-US/docs/Web",             0),
        ("https://www.coursera.org/learn/machine-learning",          0),
        ("team lunch is scheduled for friday at noon",               0),
        ("https://www.netflix.com/browse",                           0),
        ("https://www.flipkart.com/search?q=mobile",                 0),
        ("https://www.apple.com/iphone",                             0),
        ("project deadline is next monday please submit on time",    0),
        ("https://www.instagram.com/explore/",                       0),
        ("https://www.twitter.com/home",                             0),
        ("https://chat.openai.com/",                                 0),
        ("the report has been submitted to the manager",             0),
        ("https://www.naukri.com/jobs-in-india",                     0),
        ("good morning team please join the standup call",           0),
        ("https://www.geeksforgeeks.org/python-programming",         0),
        ("let us catch up tomorrow evening",                         0),
        ("can you send me the report",                               0),
        ("please review the document",                               0),
        ("happy birthday have a great day",                          0),
        ("we will discuss this in the meeting",                      0),
        ("call me when you reach home",                              0),
        ("i will be late today",                                     0),
        ("thanks for your help",                                     0),
        ("let me know your availability",                            0),
        ("we will plan the trip next week",                          0),
        ("this is a reminder for your appointment",                  0),
        ("urgent come here",                                         0),
        ("urgent call me now",                                       0),
        ("please come urgently",                                     0),
        ("urgent meeting at office",                                 0),
        ("urgent work needs to be done",                             0),
        ("https://www.bbc.com/news",                                 0),
        ("https://www.nytimes.com/",                                 0),
        ("https://www.udemy.com/course/python",                      0),
        ("see you at the office tomorrow",                           0),
    ]
    return data


# ============================================================
#  8 ML MODELS
#  IMPROVEMENT: Added Decision Tree, AdaBoost, Extra Trees
# ============================================================

def get_all_models():
    """
    Returns a dict of 8 ML algorithms.

    Why these hyperparameters?
    ─────────────────────────────────────────────────────────
    LogisticRegression : max_iter=500 ensures convergence on text data
    DecisionTree       : max_depth=10 prevents overfit on small dataset
    RandomForest       : 100 trees, well-tested default
    SVM                : linear kernel best for text; probability=True for confidence
    NaiveBayes         : alpha=0.1 Laplace smoothing handles unseen words
    KNN                : k=3 balances bias/variance on small dataset
    AdaBoost           : n_estimators=100 boosting rounds (uses Decision Trees)
    ExtraTrees         : more random than Random Forest, often more robust
    ─────────────────────────────────────────────────────────
    """
    return {
        "Logistic Regression": LogisticRegression(max_iter=500, random_state=42),
        "Decision Tree":       DecisionTreeClassifier(max_depth=10, random_state=42),
        "Random Forest":       RandomForestClassifier(n_estimators=100, random_state=42),
        "SVM":                 SVC(kernel="linear", probability=True, random_state=42),
        "Naive Bayes":         MultinomialNB(alpha=0.1),
        "KNN":                 KNeighborsClassifier(n_neighbors=3),
        "AdaBoost":            AdaBoostClassifier(n_estimators=100, random_state=42),
        "Extra Trees":         ExtraTreesClassifier(n_estimators=100, random_state=42),
    }


# ============================================================
#  TRAIN, CROSS-VALIDATE, AND COMPARE ALL 8 MODELS
# ============================================================

def train_and_compare(texts, labels, vectorizer):
    """
    Splits data 80/20, vectorizes, trains all 8 models,
    and prints a detailed comparison table.

    IMPROVEMENT: Added 5-fold cross-validation for each model.
    Cross-validation gives a more reliable estimate of model quality
    than a single train/test split.
    """
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    print(f"\n📊 Dataset Split:")
    print(f"   Training samples : {len(X_train)}")
    print(f"   Testing  samples : {len(X_test)}")

    # TF-IDF: character-level 3-4 grams — great for URLs and short text
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec  = vectorizer.transform(X_test)

    # IMPROVEMENT: cross-validation uses the full training set with 5 folds
    X_all_vec = vectorizer.transform(texts)

    # 5-fold Stratified cross-validation (keeps class ratio in each fold)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

    results = {}
    models  = get_all_models()

    print(f"\n{'='*78}")
    print(f"  📋  MODEL COMPARISON RESULTS")
    print(f"{'='*78}")
    print(f"  {'#':<3} {'Model':<22} {'Accuracy':>10} {'F1 Score':>10} {'Precision':>10} {'Recall':>10} {'CV Acc':>8}")
    print(f"  {'-'*3} {'-'*22} {'-'*10} {'-'*10} {'-'*10} {'-'*10} {'-'*8}")

    for i, (model_name, model) in enumerate(models.items(), 1):
        # Train on training set
        model.fit(X_train_vec, y_train)
        y_pred = model.predict(X_test_vec)

        # Calculate metrics
        acc       = accuracy_score(y_test, y_pred)
        f1        = f1_score(y_test, y_pred, average='weighted', zero_division=0)
        precision = precision_score(y_test, y_pred, average='weighted', zero_division=0)
        recall    = recall_score(y_test, y_pred, average='weighted', zero_division=0)

        # IMPROVEMENT: 5-fold cross-validation score
        cv_scores = cross_val_score(model, X_all_vec, labels, cv=cv, scoring='accuracy')
        cv_mean   = cv_scores.mean()

        results[model_name] = {
            "model":     model,
            "accuracy":  acc,
            "f1_score":  f1,
            "precision": precision,
            "recall":    recall,
            "cv_score":  cv_mean,
            # Combined score used for selecting best model (equal weight)
            "combined":  (f1 + acc) / 2
        }

        print(f"  {i:<3} {model_name:<22} {acc*100:>9.1f}% {f1*100:>9.1f}% "
              f"{precision*100:>9.1f}% {recall*100:>9.1f}% {cv_mean*100:>7.1f}%")

    print(f"{'='*78}")

    # IMPROVEMENT: Print per-model confusion matrix and classification report
    print_detailed_metrics(models, results, X_train_vec, X_test_vec, y_train, y_test)

    return results, X_test_vec, y_test


def print_detailed_metrics(models, results, X_train_vec, X_test_vec, y_train, y_test):
    """
    IMPROVEMENT: Print confusion matrix + precision/recall/F1 per class for all models.
    This helps students understand WHERE each model makes mistakes.
    """
    print(f"\n{'='*78}")
    print(f"  🔍  DETAILED METRICS PER MODEL")
    print(f"{'='*78}")

    for model_name, res in results.items():
        model  = res["model"]
        y_pred = model.predict(X_test_vec)

        print(f"\n  ── {model_name} ──")

        # Confusion Matrix
        cm = confusion_matrix(y_test, y_pred)
        print(f"  Confusion Matrix:")
        print(f"                   Predicted Safe  Predicted Phishing")
        if cm.shape == (2, 2):
            print(f"  Actual Safe      {cm[0][0]:<16}  {cm[0][1]}")
            print(f"  Actual Phishing  {cm[1][0]:<16}  {cm[1][1]}")
        else:
            print(f"  {cm}")

        # Per-class precision, recall, F1
        print(f"\n  Classification Report:")
        report = classification_report(
            y_test, y_pred,
            target_names=["Safe (0)", "Phishing (1)"],
            zero_division=0
        )
        # Indent each line for cleaner output
        for line in report.strip().split("\n"):
            print(f"    {line}")


# ============================================================
#  SELECT BEST MODEL
#  IMPROVEMENT: Selects by combined (F1 + Accuracy) / 2
# ============================================================

def select_best_model(results):
    """
    IMPROVEMENT: Instead of selecting only by accuracy (which can be misleading
    on imbalanced data), we combine F1-score and Accuracy equally.
    F1-score captures both precision and recall — better for phishing detection.
    """
    best_name = max(results, key=lambda n: results[n]["combined"])
    best      = results[best_name]

    print(f"\n{'='*78}")
    print(f"  🏆  BEST MODEL SELECTED: {best_name}")
    print(f"{'='*78}")
    print(f"  Accuracy   : {best['accuracy']  * 100:.1f}%")
    print(f"  F1 Score   : {best['f1_score']  * 100:.1f}%")
    print(f"  Precision  : {best['precision'] * 100:.1f}%")
    print(f"  Recall     : {best['recall']    * 100:.1f}%")
    print(f"  CV Score   : {best['cv_score']  * 100:.1f}%  (5-fold cross-validation)")
    print(f"  Combined   : {best['combined']  * 100:.1f}%  (used for selection)")
    print(f"{'='*78}")

    return best_name, best["model"], best["accuracy"], best["f1_score"]


# ============================================================
#  SAVE MODEL FILES
# ============================================================

def save_model(best_name, best_model, vectorizer, accuracy, f1):
    """Saves the best model, vectorizer, and metadata to disk."""
    with open("phish_model.pkl",  "wb") as f: pickle.dump(best_model, f)
    with open("vectorizer.pkl",   "wb") as f: pickle.dump(vectorizer, f)
    with open("model_info.pkl",   "wb") as f:
        pickle.dump({
            "model_name": best_name,
            "accuracy":   accuracy,
            "f1_score":   f1
        }, f)

    print(f"\n💾 Saved model files:")
    print(f"   phish_model.pkl  → {best_name}")
    print(f"   vectorizer.pkl   → TF-IDF (char_wb, 3-4 grams)")
    print(f"   model_info.pkl   → accuracy={accuracy*100:.1f}%, f1={f1*100:.1f}%")


# ============================================================
#  MAIN
# ============================================================

if __name__ == "__main__":
    print("=" * 78)
    print("  🛡  PhishGuard — 8-Algorithm ML Training with Cross-Validation")
    print("=" * 78)

    # Load dataset
    dataset = get_dataset()
    texts   = [d[0] for d in dataset]
    labels  = [d[1] for d in dataset]
    print(f"\n📦 Dataset: {len(texts)} samples  |  Safe={labels.count(0)}  Phishing={labels.count(1)}")

    # TF-IDF vectorizer: character n-grams work well for URLs and short text
    print("\n🔧 Vectorizer: TF-IDF | char_wb | 3-4 grams | 5000 features")
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), max_features=5000)

    # Train + compare all 8 models
    print("\n🚀 Training 8 models with cross-validation...")
    results, X_test_vec, y_test = train_and_compare(texts, labels, vectorizer)

    # Pick best and save
    best_name, best_model, best_acc, best_f1 = select_best_model(results)
    save_model(best_name, best_model, vectorizer, best_acc, best_f1)

    print("\n" + "=" * 78)
    print("  ✅ Training Complete!")
    print(f"  Best Model : {best_name}  |  Acc: {best_acc*100:.1f}%  |  F1: {best_f1*100:.1f}%")
    print("=" * 78)
    print("\n  ▶  Now run: python app.py\n")
