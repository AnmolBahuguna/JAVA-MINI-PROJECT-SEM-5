# PhishGuard Run Guide (Windows PowerShell)

This guide uses the project folder:

```text
C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved
```

## 1. Prepare the OpenRouter settings

Open PowerShell in the project folder and create `.env` only if it does not already exist. This keeps an existing key from being overwritten:

```powershell
Set-Location "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved"

if (-not (Test-Path .\.env)) {
    Copy-Item .\.env.example .\.env
}
notepad .\.env
```

In `.env`, set `OPENROUTER_API_KEY` to your rotated OpenRouter key. Keep the file in the project root, beside `run-phishguard.ps1`. It is ignored by Git. The default model is `openrouter/free`, which routes requests to an available free model. Change `OPENROUTER_MODEL` only if your OpenRouter account can use a different model.

## 2. Start everything with one command (recommended)

The helper script creates `.env` from `.env.example` if needed, loads its OpenRouter settings for the backend, prepares the Python 3.12 virtual environment and packages, and trains the model if its pickle files are missing. It starts Flask, Spring Boot, and the frontend in separate service windows. It uses the existing backend JAR when it is up to date, otherwise it starts the backend through Maven. It then tries to open the frontend in your browser; if Windows blocks that, open the URL manually.

```powershell
Set-Location "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved"
.\run-phishguard.ps1
```

If PowerShell blocks the script, allow it for the current window and retry:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\run-phishguard.ps1
```

Once the three service windows are running, open:

```text
http://127.0.0.1:8000/
```

Close each service window or press **Ctrl+C** in it to stop the service.

## 3. Start services manually

Use three PowerShell windows. The commands below assume each window starts in the project root.

### One-time Python setup

Run once from the project root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\ml_model\requirements.txt
```

Skip environment creation if `.venv\Scripts\python.exe` already exists. Run the pip install command if imports fail or dependencies were not installed.

### Window 1: train the model (first run only)

Training must run with `ml_model` as the current directory so the pickle files are saved in the right place:

```powershell
Set-Location "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved\ml_model"
..\.venv\Scripts\python.exe .\model.py
```

Wait for “Training Complete”. This creates `phish_model.pkl`, `vectorizer.pkl`, and `model_info.pkl` in `ml_model`.

### Window 1: run the ML API

After training completes, keep this service running in Window 1:

```powershell
Set-Location "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved\ml_model"
..\.venv\Scripts\python.exe .\app.py
```

The ML API listens on `http://127.0.0.1:5000`.

### Window 2: run the Java backend

The backend loads `../.env` relative to its working directory, so start it from `backend`:

```powershell
Set-Location "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved\backend"
mvn spring-boot:run
```

The Java API listens on `http://127.0.0.1:8080`. If `mvn` is not on `PATH`, install Maven 3.9+ or use the one-command helper, which checks known Maven locations.

### Window 3: run the frontend

```powershell
Set-Location "C:\Users\sheet\OneDrive\Desktop\Anmol\phishguard_improved (1)\phishguard_improved\frontend"
..\.venv\Scripts\python.exe -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/` in your browser.

## 4. Check that services are responding

Open a fourth PowerShell window:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/health
```

The ML response should show `status: running` and `model_loaded: true`. The Java API is used by the page at `/check` for classification and `/chat` for the OpenRouter assistant.

To check the chat route directly after the backend starts:

```powershell
$chatBody = @{
    message = "Give me one warning sign of a phishing email."
    history = @()
} | ConvertTo-Json -Depth 5

Invoke-RestMethod `
    -Uri "http://127.0.0.1:8080/chat" `
    -Method Post `
    -ContentType "application/json" `
    -Body $chatBody
```

Chat needs a valid `OPENROUTER_API_KEY`. The default `OPENROUTER_MODEL=openrouter/free` asks OpenRouter to route to an available free model; free-model availability and request limits can vary. You can change the model in `.env` if your OpenRouter account has access to another model. URL classification can run even when chat is not configured.

## 5. Troubleshooting

- **Chat reports it is not configured:** confirm `OPENROUTER_API_KEY` is filled in the project-root `.env`, then stop and restart the Java backend.
- **OpenRouter returns 402, 429, or a timeout:** the free model may be unavailable or rate-limited. Wait and retry, or set `OPENROUTER_MODEL` in `.env` to a model enabled for your account, then restart Java.
- **The page cannot connect to Java:** ensure the backend is running on port 8080.
- **Java says the ML backend is unavailable:** ensure Flask is running on port 5000 and that the three `.pkl` files exist in `ml_model`.
- **A port is already in use:** close the old service window before restarting that service.
- **The model or vectorizer is missing:** rerun the training command from inside `ml_model`.
- **PowerShell cannot find Python:** install Python 3.12 and its `py` launcher, then repeat the one-time setup.

.\run-phishguard.ps1
