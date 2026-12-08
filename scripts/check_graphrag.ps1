param([ValidateRange(1, 65535)][int]$Port = 8000)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $project '.venv/Scripts/python.exe'
$appUrl = "http://127.0.0.1:$Port"

function Confirm-Hash([string]$Path, [string]$Expected) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Expected) {
        throw "SHA-256 does not match the saved fingerprint for $Path"
    }
}

function Invoke-Python([string[]]$PythonArgs) {
    & $pythonExe -X utf8 @PythonArgs
    if ($LASTEXITCODE -ne 0) { throw "Check failed: $($PythonArgs -join ' ')" }
}

Push-Location -LiteralPath $project
try {
    Write-Output 'Phase 1 | Baseline and model files'
    $baseline = Get-Content -LiteralPath 'evaluation/phase1/baseline_manifest.json' -Raw | ConvertFrom-Json
    foreach ($file in $baseline.csv_sha256.PSObject.Properties) {
        Confirm-Hash "football_graph/cleaned_2026_11_09/$($file.Name)" $file.Value
    }
    $e5 = Get-Content -LiteralPath 'evaluation/phase1/e5_run.json' -Raw | ConvertFrom-Json
    foreach ($file in $e5.e5.files_sha256.PSObject.Properties) {
        Confirm-Hash "runtime/phase1/e5/$($file.Name)" $file.Value
    }
    $qwen = Get-Content -LiteralPath 'evaluation/phase1/qwen_run.json' -Raw | ConvertFrom-Json
    Confirm-Hash 'runtime/phase1/models/qwen2.5-7b-instruct-q2_k.gguf' $qwen.qwen.weights_sha256

    Write-Output 'Phase 2 | Source revisions, chunks and tokenizer'
    Invoke-Python @('-m', 'slm_graphrag.corpus', 'verify', '--tokenizer', 'runtime/phase1/e5/tokenizer.json',
                    '--output', 'runtime/phase2/vnfootball_rag_v1') | Out-Null
    $phase2 = Get-Content -LiteralPath 'runtime/phase2/vnfootball_rag_v1/manifest.json' -Raw | ConvertFrom-Json
    Write-Output "Verified $($phase2.counts.documents) documents and $($phase2.counts.chunks) chunks."

    Write-Output 'Phase 3 | Extraction development report'
    $phase3 = Get-Content -LiteralPath 'evaluation/phase3/dev_run_summary.json' -Raw | ConvertFrom-Json
    Confirm-Hash 'evaluation/phase3/dev_cases.json' $phase3.case_manifest_sha256
    Confirm-Hash 'prompts/phase3_extraction_vi.txt' $phase3.prompt_sha256
    Confirm-Hash 'runtime/phase2/vnfootball_rag_v1/manifest.json' $phase3.corpus_manifest_sha256
    Write-Output "Saved development run has $($phase3.counts.relation_candidates) candidates and $($phase3.counts.approved_relations) approvals."

    Write-Output 'Phase 4 and 5 | Active Neo4j corpus and HTTP regressions'
    $env:GRAPHRAG_NEO4J_URI = 'bolt://127.0.0.1:7688'
    $corpusDir = 'runtime/phase5/vnfootball_rag_v1_full'
    $installed = Invoke-Python @('-m', 'slm_graphrag.retrieval', 'check', '--corpus', $corpusDir)
    $graphStatus = ($installed -join "`n") | ConvertFrom-Json
    $corpusManifest = Get-Content -LiteralPath "$corpusDir/manifest.json" -Raw | ConvertFrom-Json
    if ($graphStatus.documents -ne $phase2.counts.documents -or $graphStatus.chunks -ne $phase2.counts.chunks -or
        $graphStatus.verified_claims -ne $corpusManifest.counts.edges_with_pilot_chunk) {
        throw 'Active Neo4j corpus counts do not match the Phase 2 documents and reviewed links.'
    }
    Write-Output $installed
    Invoke-Python @('scripts/check_phase5.py', '--url', $appUrl)

    Write-Output 'Phase 6 | Saved benchmark and current Python tests'
    $qa = Get-Content -LiteralPath 'evaluation/phase6/qa_report.json' -Raw | ConvertFrom-Json
    $extraction = Get-Content -LiteralPath 'evaluation/phase6/extraction_report.json' -Raw | ConvertFrom-Json
    Confirm-Hash 'evaluation/phase6/qa_cases.json' $qa.case_manifest_sha256
    Confirm-Hash 'evaluation/phase6/qa_results.jsonl' $qa.result_sha256
    Confirm-Hash 'evaluation/phase6/extraction_test.json' $extraction.case_manifest_sha256
    $benchmarkManifest = 'runtime/phase5/vnfootball_rag_v1_phase5/manifest.json'
    if (Test-Path -LiteralPath $benchmarkManifest -PathType Leaf) {
        Confirm-Hash $benchmarkManifest $qa.corpus_manifest_sha256
    } else {
        Write-Output 'The historical Phase 5 manifest was not available for the saved benchmark checksum check.'
    }
    $api = $qa.test.deployed_api
    Write-Output "Saved API benchmark scored $($api.correct)/$($api.n), including $($api.answerable_correct)/$($api.answerable_n) answerable cases."
    Invoke-Python @('-m', 'unittest', 'discover', '-s', 'tests')
    Invoke-Python @('-m', 'unittest', 'football_graph.test_chatbot')
    Write-Output "Review passed at $appUrl"
} finally {
    Pop-Location
}
