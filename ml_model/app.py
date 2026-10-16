# ============================================================
#  app.py  —  PhishGuard Flask ML API
#
#  ENDPOINTS:
#    POST /predict     ← main prediction endpoint (called by Java)
#    GET  /health      ← check if server is running
#    GET  /model-info  ← show loaded model details
#    GET  /all-models  ← compare all 5 model scores
#
#  Run: python app.py
#  URL: http://localhost:5000
# ============================================================

import pickle, re, sys
from flask import Flask, request, jsonify
from flask_cors import CORS

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

app = Flask(__name__)
CORS(app)

# ── Load saved model files ───────────────────────────────────
print("📦 Loading model files...")

try:
    with open("phish_model.pkl", "rb") as f:  model = pickle.load(f)
    print("   ✅ Model loaded")
except FileNotFoundError:
    model = None
    print("   ❌ phish_model.pkl not found — run model.py first")

try:
    with open("vectorizer.pkl", "rb") as f:   vectorizer = pickle.load(f)
    print("   ✅ Vectorizer loaded")
except FileNotFoundError:
    vectorizer = None
    print("   ❌ vectorizer.pkl not found")

try:
    with open("model_info.pkl", "rb") as f:   model_info = pickle.load(f)
    print(f"   ✅ Model info: {model_info['model_name']}  "
          f"Acc={model_info['accuracy']*100:.1f}%  F1={model_info['f1_score']*100:.1f}%")
except FileNotFoundError:
    model_info = {"model_name": "Unknown", "accuracy": 0.0, "f1_score": 0.0}
    print("   ❌ model_info.pkl not found")


# ── Input type detector ──────────────────────────────────────

def detect_input_type(text):
    t = text.lower().strip()
    if re.match(r'^(https?://|www\.)\S+', t):             return "url"
    if re.match(r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$', text.strip()):
        return "email_address"
    email_kw = ["subject:", "from:", "to:", "dear ", "unsubscribe",
                 "click here", "this email", "you have received", "your account"]
    if sum(1 for kw in email_kw if kw in t) >= 2:         return "email_content"
    return "message"


# ── Prediction ───────────────────────────────────────────────

def make_prediction(text):
    input_type = detect_input_type(text)

    if input_type == "email_address":
        return {
            "prediction": -1, "label": "Cannot Determine",
            "confidence": 0,
            "accuracy":   round(model_info["accuracy"] * 100, 1),
            "f1_score":   round(model_info["f1_score"] * 100, 1),
            "input_type": "email_address",
            "model_name": model_info["model_name"],
            "message":    "Cannot determine phishing from email address alone. Please enter the full email content or URL."
        }

    vec        = vectorizer.transform([text])
    prediction = int(model.predict(vec)[0])

    try:
        proba      = model.predict_proba(vec)[0]
        confidence = round(float(max(proba)) * 100, 1)
    except Exception:
        confidence = 0.0

    label = "Phishing" if prediction == 1 else "Safe"
    print(f"   [{input_type}] → {label} ({confidence}%)")

    return {
        "prediction": prediction,
        "label":      label,
        "confidence": confidence,
        "accuracy":   round(model_info["accuracy"] * 100, 1),
        "f1_score":   round(model_info["f1_score"] * 100, 1),
        "input_type": input_type,
        "model_name": model_info["model_name"]
    }


# ── Routes ───────────────────────────────────────────────────

@app.route("/predict", methods=["POST"])
def predict():
    if model is None or vectorizer is None:
        return jsonify({"error": "Model not loaded. Run model.py first."}), 500

    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON data received"}), 400

    text_input = data.get("text", "").strip()
    if not text_input:
        return jsonify({"error": "Field 'text' is required"}), 400
    if len(text_input) < 3:
        return jsonify({"error": "Input too short to analyze"}), 400

    print(f"\n🔍 Input: {text_input[:70]}")
    return jsonify(make_prediction(text_input))


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status":       "running",
        "model_loaded": model is not None,
        "model_name":   model_info.get("model_name", "Unknown"),
        "accuracy":     round(model_info.get("accuracy", 0) * 100, 1),
        "f1_score":     round(model_info.get("f1_score", 0) * 100, 1),
        "message":      "PhishGuard ML API is up ✅"
    })


@app.route("/model-info", methods=["GET"])
def get_model_info():
    return jsonify({
        "model_name": model_info.get("model_name", "Unknown"),
        "accuracy":   round(model_info.get("accuracy", 0) * 100, 1),
        "f1_score":   round(model_info.get("f1_score", 0) * 100, 1),
        "status":     "loaded" if model is not None else "not loaded"
    })


if __name__ == "__main__":
    print("\n🌐 Starting PhishGuard Flask server → http://localhost:5000")
    print("   Press Ctrl+C to stop\n")
    app.run(host="127.0.0.1", port=5000, debug=False)
