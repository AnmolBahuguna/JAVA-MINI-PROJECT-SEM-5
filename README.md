# 🛡 PhishGuard — Phishing Detection System

A college-level final year project that detects phishing URLs, messages, and email content using **8 ML algorithms**, a **Java Spring Boot** backend, a **Python Flask** ML backend, and a simple **HTML/CSS/JS** frontend.

---

## 📁 Project Structure

```
phishguard/
├── backend/                        ← Java Spring Boot (REST API)
│   ├── pom.xml
│   └── src/main/java/com/phishguard/
│       ├── PhishGuardApplication.java
│       ├── PhishController.java        ← REST endpoint /check
│       ├── PhishService.java           ← Calls Python ML backend
│       ├── CorsConfig.java             ← CORS configuration
│       ├── config/
│       │   └── RestTemplateConfig.java ← Reusable bean with timeouts
│       ├── dto/
│       │   ├── CheckRequest.java       ← Input DTO with validation
│       │   └── CheckResponse.java      ← Response DTO
│       └── exception/
│           └── GlobalExceptionHandler.java ← Error handling
│
├── ml_model/                       ← Python Flask ML server
│   ├── model.py                    ← Train 8 ML models, save best
│   ├── app.py                      ← Flask API server
│   └── requirements.txt
│
└── frontend/                       ← Static HTML/CSS/JS UI
    ├── index.html
    ├── script.js
    └── style.css
```

---

## 🚀 How to Run

### Step 1 — Train the ML Model
```bash
cd ml_model
pip install -r requirements.txt
python model.py
```
This trains 8 models and saves `phish_model.pkl`, `vectorizer.pkl`, `model_info.pkl`.

### Step 2 — Start the Python Flask Server
```bash
python app.py
# Runs on http://localhost:5000
```

### Step 3 — Start the Java Spring Boot Backend
```bash
cd backend
./mvnw spring-boot:run
# Runs on http://localhost:8080
```

### Step 4 — Open the Frontend
Open `frontend/index.html` directly in your browser.

---

## ✨ Improvements Summary

### Java Backend
- ✅ `CheckRequest` DTO with `@NotBlank` and `@Size` validation
- ✅ `RestTemplateConfig` bean — shared instance with connection + read timeouts
- ✅ `GlobalExceptionHandler` — clean JSON error responses for all failures
- ✅ `@Valid` on controller for automatic validation
- ✅ Specific `ResourceAccessException` handling when Flask is down
- ✅ Removed dead code, unused imports, duplicate logic

### Python ML Backend
- ✅ 8 algorithms (added Decision Tree, AdaBoost, Extra Trees)
- ✅ 5-fold Stratified cross-validation for each model
- ✅ Confusion matrix per model
- ✅ Precision, Recall, F1-score per class
- ✅ Best model selected by combined F1 + Accuracy score
- ✅ Structured for easy CSV dataset swap in future

### Frontend
- ✅ Input length validation (min 3, max 2000 chars) before sending
- ✅ Character counter on textarea
- ✅ Better error messages (specific per HTTP status)
- ✅ Result history panel (last 10 checks, in-memory)
- ✅ Warning/yellow state for error and cannot-determine results
- ✅ Updated model count from 5 → 8

---

## 📚 Technologies Used
- Java 17, Spring Boot 3.2, Maven
- Python 3, Flask, scikit-learn, numpy
- HTML5, CSS3, Vanilla JavaScript
