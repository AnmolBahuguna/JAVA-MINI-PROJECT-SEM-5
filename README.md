# 🛡 PhishGuard — Phishing Detection System

PhishGuard is a compact phishing-detection project that demonstrates a multi-component pipeline:
- a Java Spring Boot backend that validates input and forwards requests,
- a Python Flask ML service that trains and serves an ensemble text classifier (8 algorithms),
- and a small static frontend (HTML/CSS/JS) for manual testing.

**Quick links**
- Application and API URLs: [urls.md](urls.md)
- Backend main: [PhishGuardApplication.java](backend/src/main/java/com/phishguard/PhishGuardApplication.java#L1)
- Controller: [PhishController.java](backend/src/main/java/com/phishguard/PhishController.java#L1)
- Service: [PhishService.java](backend/src/main/java/com/phishguard/PhishService.java#L1)
- ML server: [ml_model/app.py](ml_model/app.py#L1)
- ML trainer: [ml_model/model.py](ml_model/model.py#L1)
- Frontend: [frontend/index.html](frontend/index.html#L1)

**Repository layout**
- `backend/`: Java Spring Boot service (REST API)
- `ml_model/`: Python Flask ML API and training script
- `frontend/`: static UI (HTML/CSS/JS)

**Detailed tree**
- `backend/`
    - `pom.xml` — Maven project file
    - `src/main/java/com/phishguard/`
        - `PhishGuardApplication.java` — Spring Boot entrypoint
        - `PhishController.java` — `POST /check` endpoint (accepts `CheckRequest`)
        - `PhishService.java` — Forwards request to Python ML (`/predict`)
        - `CorsConfig.java` — CORS allow-all for local dev
        - `config/RestTemplateConfig.java` — configured `RestTemplate` bean with timeouts
        - `dto/CheckRequest.java` — request DTO with `@NotBlank` and `@Size(max=2000)`
        - `dto/CheckResponse.java` — Java-side response representation
        - `exception/GlobalExceptionHandler.java` — maps validation & errors → clean JSON
- `ml_model/`
    - `model.py` — trains 8 classifiers, cross-validates, selects and saves best model (`phish_model.pkl`, `vectorizer.pkl`, `model_info.pkl`)
    - `app.py` — Flask API exposing `POST /predict`, `GET /health`, `GET /model-info`
    - `requirements.txt` — Python dependencies
- `frontend/`
    - `index.html` — UI
    - `script.js` — frontend logic; sends `{ input: "..." }` to Java backend at `/check`
    - `style.css` — styles

**Design notes**
- The frontend posts to the Java backend (`POST /check`) with JSON body `{ "input": "..." }`.
- The Java backend validates input, then sends `{ "text": "..." }` to the Python ML `/predict` endpoint and returns the ML response to the frontend.

**ML models**
- 8 algos implemented in `model.py`:
    - Logistic Regression, Decision Tree, Random Forest, SVM, Naive Bayes, KNN, AdaBoost, Extra Trees
- Uses TF-IDF (char_wb, 3-4 grams) — suitable for URLs and short text
- 5-fold stratified cross-validation; selects best model by combined (F1 + Accuracy)/2

**ML API contract**
- `POST /predict` (Flask)
    - Request JSON: `{ "text": "<string>" }`
    - Success response JSON (example):
        - `prediction`: 0 (Safe) | 1 (Phishing) | -1 (Cannot Determine / Error)
        - `label`: "Safe" | "Phishing" | "Cannot Determine"
        - `confidence`: probability percent (float)
        - `accuracy`, `f1_score`: model metrics
        - `input_type`: detected input type (`url`, `email_address`, `email_content`, `message`)
        - `model_name`: best model name
- `GET /health` — returns `{ status, model_loaded, model_name, accuracy, f1_score }`
- `GET /model-info` — returns model metadata

**Java backend contract**
- `POST /check` (Spring Boot)
    - Request JSON: `{ "input": "<string>" }`
    - Validated by `CheckRequest` (`@NotBlank`, `@Size(max=2000)`) — invalid inputs return `400` with `details` (see `GlobalExceptionHandler`)
    - On success the backend returns the ML response JSON directly to the frontend

---

**Prerequisites & common issues**
- Java 17+ installed (required by Spring Boot 3.2). Verify with `java -version`.
- Maven installed and on PATH (`mvn`). If you prefer, use your IDE's run configuration. If the project includes a Maven wrapper (`mvnw`) you can use that; otherwise install Maven.
- Python 3.8+ (3.10/3.11 recommended). It may be easier to use a Conda environment on Windows to avoid native-build issues.
- Important Windows note: `scikit-learn` may require Microsoft C++ Build Tools (MSVC v14+) to compile wheels if a prebuilt wheel is not available for your Python version. Two options:
    - Install the Microsoft Build Tools: https://visualstudio.microsoft.com/visual-cpp-build-tools/
    - Use Conda to install `scikit-learn` from prebuilt binaries: `conda install scikit-learn numpy`

---

**Run instructions (recommended order)**
1. Train ML (creates pickle files used by `app.py`)
```bash
cd ml_model
python -m pip install -r requirements.txt
python model.py    # outputs phish_model.pkl, vectorizer.pkl, model_info.pkl
```
2. Start ML API
```bash
python app.py      # http://localhost:5000
```
3. Start Java backend (in another terminal)
```bash
cd backend
mvn spring-boot:run
# or: ./mvnw spring-boot:run  (if mvnw exists)
```
4. Open the frontend
```bash
# Option A: open frontend/index.html in browser

# Option B: serve with a lightweight server
cd frontend
python -m http.server 8000
# then open http://localhost:8000
```

**Quick troubleshooting**
- If frontend shows `Cannot connect to the Java backend`: ensure Spring Boot is running on port 8080.
- If Java backend returns errors when calling ML: ensure Flask is running on port 5000 and `phish_model.pkl` and `vectorizer.pkl` exist in `ml_model/`.
- If `pip install -r requirements.txt` fails for `scikit-learn` on Windows, use Conda or install MSVC build tools.

---

**Developer notes**
- Validation: `CheckRequest` enforces non-empty input and maximum length; validation errors return a 400 with `details` (see `GlobalExceptionHandler`).
- Timeouts: `RestTemplateConfig` sets a 3s connect timeout and 10s read timeout to avoid blocking when the ML server is unreachable.
- Error responses: `PhishService` returns a map with `prediction=-1` and a `message` when the ML backend is unavailable; frontend maps this to a warning state.

**Where to look in code**
- Backend entry: [PhishGuardApplication.java](backend/src/main/java/com/phishguard/PhishGuardApplication.java#L1)
- Controller: [PhishController.java](backend/src/main/java/com/phishguard/PhishController.java#L1)
- Service + config: [PhishService.java](backend/src/main/java/com/phishguard/PhishService.java#L1), [RestTemplateConfig.java](backend/src/main/java/com/phishguard/config/RestTemplateConfig.java#L1)
- DTOs: [CheckRequest.java](backend/src/main/java/com/phishguard/dto/CheckRequest.java#L1), [CheckResponse.java](backend/src/main/java/com/phishguard/dto/CheckResponse.java#L1)
- ML trainer: [ml_model/model.py](ml_model/model.py#L1)
- ML API server: [ml_model/app.py](ml_model/app.py#L1)
- Frontend: [frontend/index.html](frontend/index.html#L1), [frontend/script.js](frontend/script.js#L1), [frontend/style.css](frontend/style.css#L1)

---

If you want, I can:
- add a `Makefile` / npm script to start components together,
- add a `requirements-conda.txt` or provide Conda env YAML to avoid build-tool issues,
- create a small integration test that exercises `POST /check` end-to-end (mocking ML if needed).

Which of those would you like me to do next?
