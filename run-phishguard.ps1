$ErrorActionPreference = "Stop"

$projectRoot = $PSScriptRoot
$mlDirectory = Join-Path $projectRoot "ml_model"
$frontendDirectory = Join-Path $projectRoot "frontend"
$backendPom = Join-Path $projectRoot "backend\pom.xml"
$venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
$requirements = Join-Path $mlDirectory "requirements.txt"
$envFile = Join-Path $projectRoot ".env"
$envExample = Join-Path $projectRoot ".env.example"
$modelFiles = @("phish_model.pkl", "vectorizer.pkl", "model_info.pkl")
$ports = @{ ML = 5000; Backend = 8080; Frontend = 8000 }

function Quote-PowerShellLiteral([string]$value) {
    return "'" + $value.Replace("'", "''") + "'"
}

function Test-LocalPort([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $client.Connect("127.0.0.1", $port)
        return $client.Connected
    }
    catch {
        return $false
    }
    finally {
        $client.Dispose()
    }
}

function Start-ServiceWindow([string]$title, [string]$directory, [string]$command) {
    $childScript = "`$Host.UI.RawUI.WindowTitle = $(Quote-PowerShellLiteral $title); Set-Location -LiteralPath $(Quote-PowerShellLiteral $directory); $command"
    $encodedScript = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($childScript))
    Start-Process -FilePath "powershell.exe" -ArgumentList @(
        "-NoExit",
        "-ExecutionPolicy", "Bypass",
        "-EncodedCommand", $encodedScript
    ) | Out-Null
}

if (-not (Test-Path -LiteralPath $backendPom)) {
    throw "Cannot find backend project file: $backendPom"
}
if (-not (Test-Path -LiteralPath $requirements)) {
    throw "Cannot find Python requirements file: $requirements"
}
if (-not (Test-Path -LiteralPath $envFile)) {
    if (Test-Path -LiteralPath $envExample) {
        Copy-Item -LiteralPath $envExample -Destination $envFile
        Write-Host "Created .env from .env.example. Add your OpenRouter key to .env for chatbot access."
    }
    else {
        Write-Warning "No .env file found. URL classification will still run, but chat needs OPENROUTER_API_KEY."
    }
}

if (Test-Path -LiteralPath $envFile) {
    foreach ($line in Get-Content -LiteralPath $envFile) {
        if ($line -match '^\s*(OPENROUTER_API_KEY|OPENROUTER_MODEL)\s*=\s*(.*?)\s*$') {
            $settingName = $Matches[1]
            $settingValue = $Matches[2].Trim()
            if ($settingValue.Length -ge 2 -and
                (($settingValue.StartsWith('"') -and $settingValue.EndsWith('"')) -or
                 ($settingValue.StartsWith("'") -and $settingValue.EndsWith("'")))) {
                $settingValue = $settingValue.Substring(1, $settingValue.Length - 2)
            }
            Set-Item -Path ("Env:" + $settingName) -Value $settingValue
        }
    }
}

if (-not (Test-Path -LiteralPath $venvPython)) {
    $pythonLauncher = Get-Command py -ErrorAction SilentlyContinue
    if (-not $pythonLauncher) {
        throw "Python 3.12 is required. Install Python 3.12 and its Windows py launcher, then run this script again."
    }

    & $pythonLauncher.Source -3.12 -m venv (Join-Path $projectRoot ".venv")
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the project's Python environment."
    }
}

& $venvPython -c "import flask, flask_cors, numpy, sklearn" 2>$null
if ($LASTEXITCODE -ne 0) {
    & $venvPython -m pip install -r $requirements
    if ($LASTEXITCODE -ne 0) {
        throw "Python dependency installation failed; see the pip output above."
    }
}

$missingModelFiles = @($modelFiles | Where-Object {
    -not (Test-Path -LiteralPath (Join-Path $mlDirectory $_))
})
if ($missingModelFiles.Count -gt 0) {
    Write-Host "Model files are missing; training the bundled model first."
    Push-Location $mlDirectory
    try {
        & $venvPython ".\model.py"
        if ($LASTEXITCODE -ne 0) {
            throw "Model training failed; see the output above."
        }
    }
    finally {
        Pop-Location
    }
}

$backendDirectory = Join-Path $projectRoot "backend"
$backendJar = Join-Path $backendDirectory "target\phishguard-1.0.0.jar"
$javaSources = @(Get-ChildItem (Join-Path $backendDirectory "src\main\java") -Recurse -File -Filter "*.java")
$latestJavaSource = $javaSources | Sort-Object LastWriteTime -Descending | Select-Object -First 1
$usePackagedJar = (Test-Path -LiteralPath $backendJar) -and
    ($null -ne $latestJavaSource) -and
    ((Get-Item -LiteralPath $backendJar).LastWriteTime -ge $latestJavaSource.LastWriteTime)

if ($usePackagedJar) {
    $java = Get-Command java -ErrorAction SilentlyContinue
    if (-not $java) {
        throw "Java was not found on PATH. Install Java 17 or later."
    }
    $javaCommand = Quote-PowerShellLiteral $java.Source
    # Keep the ML call on IPv4 loopback even if the packaged properties are older.
    $backendCommand = "`$env:ML_BACKEND_URL = 'http://127.0.0.1:5000/predict'; & $javaCommand -jar '.\target\phishguard-1.0.0.jar'"
}
else {
    $maven = Get-Command mvn -ErrorAction SilentlyContinue
    if ($maven) {
        $mavenCommand = Quote-PowerShellLiteral $maven.Source
    }
    else {
        $mavenCandidates = @(
            (Join-Path $projectRoot "backend\mvnw.cmd"),
            (Join-Path $env:LOCALAPPDATA "Programs\Apache\Maven\apache-maven-3.9.11\bin\mvn.cmd")
        )
        $mavenPath = $mavenCandidates | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
        if (-not $mavenPath) {
            throw "Maven was not found and there is no up-to-date backend JAR. Install Maven 3.9+ or add mvn to PATH."
        }
        $mavenCommand = Quote-PowerShellLiteral $mavenPath
    }
    $backendCommand = "& $mavenCommand -f 'pom.xml' spring-boot:run"
}

if (-not (Test-LocalPort $ports.ML)) {
    Start-ServiceWindow "PhishGuard - ML API" $mlDirectory "& $(Quote-PowerShellLiteral $venvPython) '.\app.py'"
}
else {
    Write-Host "Using the existing ML service on port $($ports.ML)."
}

if (-not (Test-LocalPort $ports.Backend)) {
    Start-ServiceWindow "PhishGuard - Java Backend" $backendDirectory $backendCommand
}
else {
    Write-Host "Using the existing Java backend on port $($ports.Backend)."
}

if (-not (Test-LocalPort $ports.Frontend)) {
    Start-ServiceWindow "PhishGuard - Frontend" $frontendDirectory "& $(Quote-PowerShellLiteral $venvPython) -m http.server 8000 --bind 127.0.0.1"
}
else {
    Write-Host "Using the existing frontend on port $($ports.Frontend)."
}

Write-Host ""
Write-Host "PhishGuard services started in separate PowerShell windows."
Write-Host "Frontend: http://127.0.0.1:8000/"
Write-Host "Backend:  http://127.0.0.1:8080/check"
Write-Host "Chat:     http://127.0.0.1:8080/chat"
Write-Host "ML API:   http://127.0.0.1:5000/health"
Write-Host "Close each service window or press Ctrl+C in it to stop that service."

for ($attempt = 0; $attempt -lt 40 -and -not (Test-LocalPort $ports.Backend); $attempt++) {
    Start-Sleep -Milliseconds 500
}
if (-not (Test-LocalPort $ports.Backend)) {
    Write-Warning "Java backend did not become ready on port $($ports.Backend). Check the Java backend window for startup errors."
}

for ($attempt = 0; $attempt -lt 20 -and -not (Test-LocalPort $ports.Frontend); $attempt++) {
    Start-Sleep -Milliseconds 500
}
try {
    Start-Process -FilePath "http://127.0.0.1:8000/" -ErrorAction Stop | Out-Null
}
catch {
    Write-Warning "Open the frontend manually at http://127.0.0.1:8000/"
}
