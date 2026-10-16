# PhishGuard: Project Description and Complete Flow

## 1. What this project does

PhishGuard is a local web application for checking whether a URL, message, or email excerpt resembles phishing. A user pastes text into a browser page. The page sends it to a Java Spring Boot API, which forwards it to a Python Flask service. Flask applies a saved scikit-learn text classifier and sends a prediction back through Java to the page.

The result is a machine-learning classification, not a guarantee that a URL or message is safe. The bundled training examples are small and manually written, so this repository is best treated as an educational demonstration and local prototype.

## 2. Main components

```text
phishguard_improved/
├── frontend/                 Browser UI (HTML, CSS, JavaScript)
├── backend/                  Spring Boot REST API (Java 17, Maven)
├── ml_model/                 Flask API, training code, and model files
├── backend/                   Also exposes /chat, a server-side OpenRouter proxy
├── run-phishguard.ps1        Windows helper to start all three services
├── README.md                 Setup and project overview
├── THEORY.md                 ML and design background
└── urls.md                   Local URLs and run instructions
```

### Frontend

- `frontend/index.html` defines the input form, result area, recent-check history, and informational panels.
- `frontend/style.css` controls the page layout and visual states for safe, phishing, warning, and loading results.
- `frontend/script.js` validates input, calls the Java API, renders results, and keeps up to ten recent checks in page memory.

The frontend does not call the ML service directly. Its configured backend URL is `http://127.0.0.1:8080/check`.
The AI chat panel also calls the Java backend at `http://127.0.0.1:8080/chat`; the OpenRouter key stays in the backend environment and is never placed in browser JavaScript.

### Java backend

- `PhishGuardApplication.java` starts the Spring Boot application.
- `PhishController.java` exposes `POST /check` and accepts a `CheckRequest`.
- `ChatController.java` exposes `POST /chat`; `ChatService.java` sends a bounded conversation to OpenRouter and returns the assistant reply.
- `CheckRequest.java` defines the `input` field and applies bean validation.
- `PhishService.java` converts the request into the ML service's expected shape and makes the HTTP call.
- `RestTemplateConfig.java` creates the shared HTTP client with connection and response timeouts.
- The OpenRouter HTTP client has a longer response timeout for model generation. Its key is read from `OPENROUTER_API_KEY`, and its model can be set with `OPENROUTER_MODEL`.
- `GlobalExceptionHandler.java` formats validation and unexpected errors as JSON.
- `CorsConfig.java` configures cross-origin access for local browser development.
- `application.properties` sets the Java server port and includes an ML URL property.

### Python ML service

- `ml_model/model.py` contains the sample dataset, candidate classifiers, evaluation and model-saving code.
- `ml_model/app.py` loads the saved artifacts and exposes prediction and status routes.
- `phish_model.pkl` stores the selected fitted classifier.
- `vectorizer.pkl` stores the fitted TF-IDF feature transformer used by that classifier.
- `model_info.pkl` stores the selected model name and evaluation metrics.

The pickle files are generated artifacts. `model.py` writes them to its current working directory, so run it from `ml_model/` as described in `urls.md`.

## 3. End-to-end request flow

```mermaid
sequenceDiagram
    actor User
    participant Browser as Frontend (port 8000)
    participant Java as Spring Boot (port 8080)
    participant Flask as Flask ML API (port 5000)
    participant Model as Saved vectorizer and classifier

    User->>Browser: Paste URL or text and click Check Now
    Browser->>Browser: Trim and validate input (3–2000 characters)
    Browser->>Java: POST /check {"input":"..."}
    Java->>Java: Validate CheckRequest
    Java->>Flask: POST /predict {"text":"..."}
    Flask->>Flask: Check model availability and input
    Flask->>Flask: Detect broad input type
    alt Bare email address
        Flask-->>Java: prediction -1, Cannot Determine, explanation
    else URL, email content, or message
        Flask->>Model: Transform text to TF-IDF features, then predict
        Model-->>Flask: Class and (when supported) class probabilities
        Flask-->>Java: Prediction, label, confidence, metrics, input type
    end
    Java-->>Browser: Return ML response JSON
    Browser->>Browser: Render result and add it to recent history
    Browser-->>User: Show Safe, Phishing, or Cannot Determine
```

### Step-by-step details

1. **The user enters text.** The page accepts a URL, message, or email content in a textarea. Its `maxlength` is 2,000 characters, and JavaScript also checks that trimmed input is at least 3 characters.
2. **The browser submits JSON.** `script.js` sends a POST request to `/check` with `Content-Type: application/json` and body `{ "input": "the user's text" }`. While waiting, the page displays its loading state and hides any old result.
3. **Spring validates the request.** `PhishController` binds the JSON to `CheckRequest`. `@NotBlank` rejects blank text and `@Size(max=2000)` caps its length. The controller delegates work to `PhishService`.
4. **Java calls Flask.** `PhishService` changes the field name from `input` to `text`, then posts `{ "text": "the user's text" }` to `http://localhost:5000/predict`. The shared `RestTemplate` uses a 3-second connection timeout and a 10-second read timeout.
5. **Flask checks and interprets the input.** The route rejects missing JSON, a missing/blank `text`, and text shorter than 3 characters. `detect_input_type` uses simple patterns and keywords to assign `url`, `email_address`, `email_content`, or `message`.
6. **Flask predicts.** A bare email address gets a special `prediction: -1` response because an address alone contains no message or link context. For other inputs, Flask transforms the text with the saved vectorizer and calls the saved classifier. It attempts to obtain the largest predicted class probability as `confidence`.
7. **The result returns to the browser.** Java returns the response body from Flask. The frontend maps prediction `0` to Safe, `1` to Phishing, and `-1` to a warning or information state. It shows available confidence and model metrics, then adds the input to an in-memory history capped at ten entries.

### AI assistant chat flow

The assistant panel sends `POST /chat` to Spring with a current `message` and up to twelve prior user/assistant messages. Java validates the input, adds a fixed PhishGuard-focused system instruction, and sends the conversation to OpenRouter's Chat Completions endpoint using the server-side bearer key. It returns only the assistant's text as `{ "reply": "..." }`. The browser appends the messages safely as text, keeps recent conversational context in memory, and provides a Clear chat button. It does not persist chat history across page refreshes.

Set `OPENROUTER_API_KEY` in the project-root `.env` file (copy `.env.example` first). Optionally set `OPENROUTER_MODEL`; the default is `openai/gpt-4o-mini`. Spring Boot loads `../.env` when launched from `backend/`. For example:

```powershell
Copy-Item .env.example .env
notepad .env
.\run-phishguard.ps1
```

Never commit a real API key or put it in frontend files. Chat requires a valid OpenRouter key, account access/credits, and access to the configured model. The chat proxy returns clear errors for missing/invalid keys, rate limits, timeouts, and provider failures.

## 4. API contracts

### Browser to Java

`POST http://127.0.0.1:8080/check`

Request:

```json
{"input":"https://example.com/account"}
```

The request field must be non-blank and at most 2,000 characters. Java DTO validation returns HTTP 400 for violations.

### Java to Flask

`POST http://localhost:5000/predict`

Request:

```json
{"text":"https://example.com/account"}
```

Typical success response:

```json
{
  "prediction": 0,
  "label": "Safe",
  "confidence": 91.2,
  "accuracy": 87.5,
  "f1_score": 86.9,
  "input_type": "url",
  "model_name": "Logistic Regression"
}
```

The values above illustrate the response shape only; actual metrics and predictions depend on the saved model. The fields mean:

- `prediction`: `0` means Safe, `1` means Phishing, and `-1` means the service cannot determine a result or returned an error result.
- `label`: display-friendly prediction label.
- `confidence`: maximum class probability reported by the classifier, as a percentage, if probability output is available. It should not be read as a security guarantee.
- `accuracy` and `f1_score`: evaluation metrics stored with the chosen model, expressed as percentages by the API. They are not a per-input correctness score.
- `input_type`: the heuristic category assigned by Flask.
- `model_name`: the classifier selected during training.

Flask also provides `GET /health` for service/model status and `GET /model-info` for model name and stored metrics. The header comment in `app.py` mentions `/all-models`, but the current file does not define that route.

### Chat endpoint

`POST http://127.0.0.1:8080/chat`

Request:

```json
{
  "message": "What are common signs of a phishing email?",
  "history": [
    {"role": "user", "content": "What does phishing mean?"},
    {"role": "assistant", "content": "Phishing is a deceptive attempt to steal information..."}
  ]
}
```

Success response is `{ "reply": "..." }`. The current message is limited to 2,000 characters and history to 12 messages. Only `user` and `assistant` roles are accepted. The OpenRouter request follows its Chat Completions API format and uses the configured model and a 700-token output limit.

## 5. How training works

When `model.py` runs, it performs these steps:

1. **Build the examples.** `get_dataset()` returns a list of text and binary label pairs. Label `0` is Safe and label `1` is Phishing. The examples are embedded directly in the source file.
2. **Create text features.** `TfidfVectorizer` uses `analyzer="char_wb"`, n-gram sizes 3 and 4, and up to 5,000 features. This represents repeated character fragments and can capture patterns in URLs and short text.
3. **Split the sample data.** `train_test_split` holds out 20% for a test set and uses stratification to preserve the class ratio.
4. **Compare eight classifiers.** The script fits Logistic Regression, Decision Tree, Random Forest, linear SVM, Multinomial Naive Bayes, KNN, AdaBoost, and Extra Trees. It reports test accuracy, weighted precision, weighted recall, weighted F1, a five-fold cross-validation accuracy, confusion matrices, and classification reports.
5. **Choose a winner.** The selected classifier maximizes `(test F1 + test accuracy) / 2` on the holdout set.
6. **Save artifacts.** The winning fitted estimator, fitted vectorizer, and selected model metrics are serialized to the three `.pkl` files.

The saved vectorizer and classifier must be used together: the vectorizer creates the feature layout the classifier was trained on. If the training data or feature settings change, rerun training and restart Flask so it loads the new artifacts.

## 6. Starting the local application

The simplest Windows workflow is to run `run-phishguard.ps1` from the `phishguard_improved` directory. It checks for a Python 3.12 virtual environment, installs the listed Python dependencies if imports fail, trains if any expected model artifact is missing, locates Maven, and opens service windows for ML, Java, and the static frontend.

Manual startup, from the `phishguard_improved` directory:

1. Create a Python 3.12 virtual environment and install `ml_model/requirements.txt` if this has not been done.
2. In one terminal, run the trainer from the ML directory: `..\.venv\Scripts\python.exe .\model.py`.
3. In another terminal, start Flask from `ml_model/`: `..\.venv\Scripts\python.exe .\app.py`.
4. In another terminal, start the Java API from `backend/`: `mvn spring-boot:run`.
5. In another terminal, serve `frontend/`: `..\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1`.
6. Open `http://127.0.0.1:8000/` in the browser.

The services need to remain running while the page is in use. The loopback addresses are local to this computer.

## 7. Error handling and validation

- The frontend catches network errors and displays a message that the Java API may not be running.
- Spring's `GlobalExceptionHandler` returns JSON for DTO validation errors and unexpected Java exceptions.
- `PhishService` catches connection/time-out errors and returns a map with `prediction: -1`, label `Error`, and a user-readable message.
- Flask returns HTTP 400 for malformed/missing input and HTTP 500 when the model or vectorizer is unavailable.
- Flask's `/health` reports `model_loaded` based on whether the classifier object loaded. The prediction route checks both classifier and vectorizer before use.

## 8. Code-level caveats to keep in mind

These describe the current implementation and are useful when explaining or extending it:

1. **The examples are very limited.** The dataset is small, synthetic, and hand-authored. Test-set and cross-validation scores from this data do not establish real-world detection quality.
2. **The evaluation has a data-leakage issue.** The vectorizer is fitted on `X_train`, but the cross-validation call uses `X_all_vec`, which was already transformed by that vectorizer. Thus each CV fold does not independently fit its text vocabulary. For a robust evaluation, place vectorization and classification in a scikit-learn `Pipeline` and cross-validate the pipeline using raw texts.
3. **The holdout set influences model selection.** The same test accuracy and F1 used to choose the winner are reported as its metrics. A separate untouched final test set would give a less biased estimate after selection.
4. **Probability is model-dependent.** Flask catches failures from `predict_proba` and reports confidence as `0.0`; otherwise it reports the largest class probability. This value is not necessarily calibrated.
5. **Input type detection is heuristic.** A few regular expressions and keywords decide the category; it does not parse email structure or verify URLs.
6. **The ML URL setting is currently not wired into the service.** `application.properties` defines `ml.backend.url`, but `PhishService` uses the hard-coded `http://localhost:5000/predict` constant.
7. **The Java response DTO is not used by the controller.** The controller and service currently pass a generic `Map`, despite `CheckResponse.java` existing in the source tree.
8. **CORS and server configuration are for local development.** CORS allows all origins. Flask binds to `127.0.0.1` and uses Flask's built-in server. A public deployment would need appropriately restricted origins, secure transport, authentication, and production serving configuration.
9. **Model pickle files must be trusted.** Python pickle artifacts can execute code when loaded; only load artifacts generated by a trusted training process.
10. **Docs and implementation differ slightly.** The Flask source does not implement `/all-models`, even though its header comment lists it. The API's actual route definitions are in `app.py`.

## 9. Short explanation for a presentation

“PhishGuard is a three-part phishing text checker. The browser collects a URL or message and sends it to a Spring Boot API. Spring validates the input and forwards it to a Flask service. Flask converts the text into character-level TF-IDF features and uses the best saved scikit-learn classifier selected by the training script. The prediction and its metadata return to the page, which displays Safe, Phishing, or Cannot Determine. The project demonstrates a full-stack ML inference flow, but its small hand-written training set means it is not suitable as a production phishing defense.”
