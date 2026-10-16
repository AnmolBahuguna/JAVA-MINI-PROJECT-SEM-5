# PhishGuard URLs and Run Guide

These are the local development URLs for the running PhishGuard application. The services must be running for the links to work.

For copy-paste setup, training, startup, health-check, and chat commands, see [RUN_GUIDE.md](RUN_GUIDE.md).

## Requirements

- Java 17
- Maven 3.9 or later
- Python 3.12 (recommended for the pinned ML dependencies)
- An OpenRouter API key is required for the AI assistant; URL classification works independently of chat.

The OpenRouter key belongs in `.env` in the project root. The backend loads this file when run from `backend/`; `.env` is ignored by Git. Keep the key server-side and never put it in frontend files. See the run guide for safe setup commands.

```powershell
notepad .env
```

### Start all services with one script (recommended)

From PowerShell, run:

```powershell
cd "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved"
.\run-phishguard.ps1
```

The script sets up the Python environment and dependencies if needed, trains the model if its saved files are missing, then opens the ML API, Java backend, and frontend in separate PowerShell windows. If Windows blocks the script, run it for this window with:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run-phishguard.ps1
```

To stop a service, press **Ctrl+C** in its PowerShell window or close that window.

### Start services manually

Use these steps if you prefer to start each component yourself. Run the commands below in **three separate PowerShell windows**. In each window, change directory to the project folder first:

```powershell
cd "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved"
```

### 1. Set up the Python environment (first run only)

From the project folder:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\ml_model\requirements.txt
```

If the `.venv` environment has already been created, skip the first command.

### 2. Train the model (first run, or after changing the training data)

```powershell
cd .\ml_model
..\.venv\Scripts\python.exe .\model.py
```

The trainer creates `phish_model.pkl`, `vectorizer.pkl`, and `model_info.pkl` in `ml_model`.

### 3. Start the ML API

In the first PowerShell window, from the project folder:

```powershell
cd .\ml_model
..\.venv\Scripts\python.exe .\app.py
```

Leave this window open while using the app.

### 4. Start the Java backend

In the second PowerShell window, from the project folder:

```powershell
cd .\backend
mvn spring-boot:run
```

If Maven is installed outside `PATH`, run it using the full path to `mvn.cmd`.

### 5. Start the frontend

In the third PowerShell window, from the project folder:

```powershell
cd .\frontend
..\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1
```

Leave this window open too. Open the frontend URL below in a browser.

To stop any service, press **Ctrl+C** in that service's PowerShell window.

## Open the application

| Component | URL | Notes |
| --- | --- | --- |
| Frontend | [http://127.0.0.1:8000/](http://127.0.0.1:8000/) | Open this page in your browser to use PhishGuard. |

## Backend API

| Method | URL | Purpose |
| --- | --- | --- |
| `POST` | [http://127.0.0.1:8080/check](http://127.0.0.1:8080/check) | Analyze input submitted by the frontend. Send JSON such as `{"input":"https://example.com"}`. |

## Machine-learning API

| Method | URL | Purpose |
| --- | --- | --- |
| `POST` | [http://127.0.0.1:5000/predict](http://127.0.0.1:5000/predict) | Get a prediction directly from the ML service. Send JSON such as `{"text":"https://example.com"}`. |
| `GET` | [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health) | Check that the ML service is running and its model is loaded. |
| `GET` | [http://127.0.0.1:5000/model-info](http://127.0.0.1:5000/model-info) | Read the loaded model's name and metrics. |

## AI assistant API

| Method | URL | Purpose |
| --- | --- | --- |
| `POST` | [http://127.0.0.1:8080/chat](http://127.0.0.1:8080/chat) | Send a message and recent conversation context to the OpenRouter model. Requires `OPENROUTER_API_KEY` in the backend process environment. |

## Request flow

```text
Browser: http://127.0.0.1:8000/
    -> Spring Boot: POST http://127.0.0.1:8080/check
        -> Flask ML: POST http://127.0.0.1:5000/predict
```

The URLs use the loopback address (`127.0.0.1`), so they are for this computer only; they are not public deployment URLs. The Flask service is configured to listen on localhost.
