param(
    [ValidateRange(1, 65535)][int]$Port = 8000,
    [switch]$Background,
    [string]$JavaExe,
    [string]$Device = 'Vulkan1'
)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $project '.venv/Scripts/python.exe'
$runtime = Join-Path $project 'runtime/graphrag'
$corpusDir = Join-Path $project 'runtime/phase5/vnfootball_rag_v1_full'
$appUrl = "http://127.0.0.1:$Port"
$modelUrl = 'http://127.0.0.1:11434/v1'
$modelAlias = 'qwen2.5:7b'
$corpusId = Split-Path -Leaf $corpusDir

function Test-Listener([int]$ServicePort) {
    [bool](netstat.exe -ano -p TCP | Select-String ":$ServicePort\s+\S+\s+LISTENING")
}

function Confirm-Chatbot {
    $health = Invoke-RestMethod "$appUrl/api/health" -TimeoutSec 8
    if ($health.status -ne 'ok' -or $health.nodes -ne 1130 -or $health.relationships -ne 13380) {
        throw "Unexpected football dataset at $appUrl"
    }
    $probeRequest = @{
        Uri = "$appUrl/api/v1/ask"
        TimeoutSec = 12
        Method = 'Post'
        ContentType = 'application/json'
        Body = '{"question":"scope check"}'
    }
    $probe = Invoke-RestMethod @probeRequest
    if ($probe.scope.corpus_id -ne $corpusId) {
        throw "Expected corpus $corpusId at $appUrl"
    }
}

function Confirm-Model {
    $models = Invoke-RestMethod "$modelUrl/models" -TimeoutSec 5 -Headers @{ Authorization = 'Bearer ollama' }
    if ($modelAlias -notin $models.data.id) {
        throw "Expected model $modelAlias at $modelUrl"
    }
}

if (!(Test-Path -LiteralPath $pythonExe -PathType Leaf)) {
    throw "Python environment is missing at $pythonExe. See docs/SLM_GRAPHRAG.md."
}

Push-Location -LiteralPath $project
try {
    $chatRunning = Test-Listener $Port
    if ($chatRunning) {
        try {
            Confirm-Chatbot
        } catch {
            throw "A service is already listening on port $Port. $($_.Exception.Message) See docs/SLM_GRAPHRAG.md."
        }
    }

    New-Item -ItemType Directory -Path $runtime -Force | Out-Null
    $env:GRAPHRAG_BACKEND = 'neo4j'
    $env:GRAPHRAG_NEO4J_URI = 'bolt://127.0.0.1:7688'
    $env:NEO4J_URI = $env:GRAPHRAG_NEO4J_URI
    $env:GRAPHRAG_CORPUS_DIR = $corpusDir
    $env:GRAPHRAG_LLM_BASE_URL = $modelUrl
    $env:GRAPHRAG_LLM_MODEL = $modelAlias
    $env:GRAPHRAG_LLM_API_KEY = 'ollama'
    $env:LLM_BASE_URL = $modelUrl
    $env:LLM_MODEL = $modelAlias
    $env:LLM_API_KEY = 'ollama'

    if (!(Test-Path -LiteralPath (Join-Path $corpusDir 'manifest.json') -PathType Leaf)) {
        & $pythonExe -X utf8 -m slm_graphrag.corpus.phase5 --full --output $corpusDir
        if ($LASTEXITCODE -ne 0) { throw 'Corpus build failed. See docs/SLM_GRAPHRAG.md.' }
    }
    if (!(Test-Path -LiteralPath (Join-Path $project 'runtime/phase1/e5/model_qint8_avx512_vnni.onnx') -PathType Leaf)) {
        throw 'The local E5 model is missing. See docs/SLM_GRAPHRAG.md.'
    }

    & (Join-Path $PSScriptRoot 'start_phase4_neo4j.ps1') -JavaExe $JavaExe
    $installed = & $pythonExe -X utf8 -m slm_graphrag.retrieval check --corpus $corpusDir 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Output "Importing the full Phase 2 corpus and building its indexes."
        $installed = & $pythonExe -X utf8 -m slm_graphrag.retrieval import --corpus $corpusDir 2>&1
        if ($LASTEXITCODE -ne 0) { throw "Corpus import failed. Verify the Neo4j baseline on port 7688. $installed" }
    }
    $graphStatus = ($installed -join "`n") | ConvertFrom-Json
    if ($graphStatus.baseline_nodes -ne 1130 -or $graphStatus.baseline_edges -ne 13380) {
        throw 'Neo4j does not have the expected 1,130 nodes and 13,380 relationships.'
    }
    Write-Output "Neo4j is ready with $($graphStatus.documents) documents, $($graphStatus.chunks) chunks and $($graphStatus.verified_claims) verified claims in $corpusId."

    if (!(Test-Listener 11434)) {
        $llama = Join-Path $project 'runtime/phase1/llama-b13004/llama-server.exe'
        $weights = Join-Path $project 'runtime/phase1/models/qwen2.5-7b-instruct-q2_k.gguf'
        foreach ($asset in @($llama, $weights)) {
            if (!(Test-Path -LiteralPath $asset -PathType Leaf)) { throw "Missing model asset $asset" }
        }
        $llamaArgs = @('--model', ('"' + $weights + '"'), '--host', '127.0.0.1', '--port', '11434',
                       '--alias', $modelAlias, '--api-key', 'ollama', '--device', $Device, '--ctx-size', '4096',
                       '--parallel', '1', '--no-ui')
        $qwenStart = @{
            FilePath = $llama
            WorkingDirectory = Split-Path -Parent $llama
            ArgumentList = $llamaArgs
            WindowStyle = 'Hidden'
            PassThru = $true
            RedirectStandardOutput = Join-Path $runtime 'qwen.stdout.log'
            RedirectStandardError = Join-Path $runtime 'qwen.stderr.log'
        }
        $qwen = Start-Process @qwenStart
        $deadline = [DateTime]::UtcNow.AddSeconds(90)
        do {
            if ($qwen.HasExited) { throw "Qwen stopped during startup. See $runtime/qwen.stderr.log" }
            try {
                Confirm-Model
                break
            } catch {
                if ([DateTime]::UtcNow -ge $deadline) { throw "Qwen is unavailable. See $runtime/qwen.stderr.log" }
                Start-Sleep -Milliseconds 500
            }
        } while ($true)
    } else {
        Confirm-Model
    }

    if ($chatRunning) {
        Write-Output "GraphRAG is already running at $appUrl with $corpusId"
        return
    }

    $uvicornArgs = @('-X', 'utf8', '-m', 'uvicorn', 'football_graph.chatbot.app:app',
                     '--host', '127.0.0.1', '--port', $Port)
    Write-Output "Chatbot URL $appUrl"
    if (!$Background) {
        & $pythonExe @uvicornArgs
        if ($LASTEXITCODE -ne 0) { throw "Uvicorn exited with code $LASTEXITCODE" }
        return
    }

    $chatStart = @{
        FilePath = $pythonExe
        WorkingDirectory = $project
        ArgumentList = $uvicornArgs
        WindowStyle = 'Hidden'
        PassThru = $true
        RedirectStandardOutput = Join-Path $runtime "chatbot-$Port.stdout.log"
        RedirectStandardError = Join-Path $runtime "chatbot-$Port.stderr.log"
    }
    $chat = Start-Process @chatStart
    $chat.Id | Set-Content -LiteralPath (Join-Path $runtime "chatbot-$Port.pid") -Encoding ASCII
    $deadline = [DateTime]::UtcNow.AddSeconds(40)
    do {
        if ($chat.HasExited) { throw "Uvicorn stopped during startup. See $runtime/chatbot-$Port.stderr.log" }
        try {
            Confirm-Chatbot
            Write-Output "GraphRAG is ready at $appUrl with $corpusId"
            return
        } catch {
            if ([DateTime]::UtcNow -ge $deadline) { throw }
            Start-Sleep -Milliseconds 500
        }
    } while ($true)
} finally {
    Pop-Location
}
