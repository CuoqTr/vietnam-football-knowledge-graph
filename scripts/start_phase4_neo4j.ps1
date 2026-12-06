param([string]$JavaExe)

$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$run = Join-Path $project 'runtime/phase4'
$neoDir = Join-Path $run 'neo4j-preview'
$configDir = Join-Path $neoDir 'conf'
$pythonExe = Join-Path $project '.venv/Scripts/python.exe'
$libraryDir = Join-Path $project 'football_graph/network_analysis/runtime/neo4j-community-5.26.0/lib'
if ((netstat.exe -ano -p TCP | Select-String ':7688\s+\S+\s+LISTENING').Count) {
    Write-Output 'Port 7688 is already active. Use the retrieval check command to verify its corpus.'
    return
}

if (!$JavaExe) {
    $bundledJre = Join-Path $project 'football_graph/network_analysis/runtime/jdk-21.0.13+9-jre'
    $JavaExe = Join-Path $bundledJre 'bin/java.exe'
    if ((Test-Path -LiteralPath $JavaExe) -and $JavaExe -match '[^\x00-\x7F]') {
        $localJre = Join-Path ([IO.Path]::GetTempPath()) 'football-graph-jre-21.0.13'
        $JavaExe = Join-Path $localJre 'bin/java.exe'
        if ($localJre -match '[^\x00-\x7F]') {
            throw 'Pass -JavaExe with the path to Java 21 in an ASCII directory.'
        }
        if (!(Test-Path -LiteralPath $JavaExe) -or !(Test-Path -LiteralPath (Join-Path $localJre 'lib/modules'))) {
            if (Test-Path -LiteralPath $localJre) {
                $localJre += '-' + [Guid]::NewGuid().ToString('N')
                $JavaExe = Join-Path $localJre 'bin/java.exe'
            }
            Copy-Item -LiteralPath $bundledJre -Destination $localJre -Recurse
        }
    }
}
foreach ($path in @($pythonExe, $libraryDir, $JavaExe)) {
    if (!(Test-Path -LiteralPath $path)) { throw "Missing local runtime $path" }
}
New-Item -ItemType Directory -Path $configDir -Force | Out-Null
$dataDir = Join-Path $neoDir 'data'
if (!(Test-Path -LiteralPath $dataDir)) {
    $baselineCopy = Join-Path $project 'football_graph/clean_neo4j/neo4j_home/data'
    if (Test-Path -LiteralPath $baselineCopy -PathType Container) {
        Copy-Item -LiteralPath $baselineCopy -Destination $dataDir -Recurse
    }
}
$config = Join-Path $configDir 'neo4j.conf'
if (!(Test-Path -LiteralPath $config)) {
    @'
dbms.security.auth_enabled=false
dbms.usage_report.enabled=false
server.default_listen_address=127.0.0.1
server.default_advertised_address=127.0.0.1
server.bolt.enabled=true
server.bolt.listen_address=127.0.0.1:7688
server.bolt.advertised_address=127.0.0.1:7688
server.http.enabled=false
server.https.enabled=false
server.memory.pagecache.size=128m
'@ | Set-Content -LiteralPath $config -Encoding ASCII
}

$shortPaths = @'
import ctypes
import sys
from pathlib import Path

for value in sys.argv[1:]:
    original = Path(value).resolve(strict=True)
    buffer = ctypes.create_unicode_buffer(32768)
    if not ctypes.windll.kernel32.GetShortPathNameW(str(original), buffer, len(buffer)):
        raise OSError(f"No Windows short path for {original}")
    if not buffer.value.isascii() or not Path(buffer.value).samefile(original):
        raise ValueError(f"Java needs an ASCII path for {original}")
    print(buffer.value)
'@ | & $pythonExe -X utf8 - $neoDir $libraryDir $JavaExe
if ($LASTEXITCODE -ne 0 -or $shortPaths.Count -ne 3) { throw 'Could not resolve Java and Neo4j runtime paths' }
$shortNeo = $shortPaths[0]
$shortLib = $shortPaths[1]
$shortJava = $shortPaths[2]
$arguments = @(
    '-Xshare:off', '-Xms128m', '-Xmx384m', '--add-opens=java.base/java.nio=ALL-UNNAMED',
    '--add-opens=java.base/java.io=ALL-UNNAMED', '--enable-native-access=ALL-UNNAMED',
    '-cp', ('"' + $shortLib + '\*"'), 'org.neo4j.server.CommunityEntryPoint',
    ('"--home-dir=' + $shortNeo + '"'), ('"--config-dir=' + (Join-Path $shortNeo 'conf') + '"')
)
$process = Start-Process -FilePath $shortJava -WorkingDirectory $shortNeo -ArgumentList $arguments `
    -RedirectStandardOutput (Join-Path $run 'neo4j.stdout.log') `
    -RedirectStandardError (Join-Path $run 'neo4j.stderr.log') -PassThru -WindowStyle Hidden
$process.Id | Set-Content -LiteralPath (Join-Path $run 'neo4j.pid') -Encoding ASCII
$deadline = [DateTime]::UtcNow.AddSeconds(45)
while ([DateTime]::UtcNow -lt $deadline) {
    if ($process.HasExited) { throw "Neo4j stopped during startup. See $run/neo4j.stderr.log" }
    if ((netstat.exe -ano -p TCP | Select-String "127\.0\.0\.1:7688\s+\S+\s+LISTENING\s+$($process.Id)\s*$").Count) {
        Write-Output "Neo4j is listening at bolt://127.0.0.1:7688 (PID $($process.Id))."
        return
    }
    Start-Sleep -Milliseconds 650
}
throw "Neo4j did not open the port within the startup check. See $run/neo4j.stderr.log"
