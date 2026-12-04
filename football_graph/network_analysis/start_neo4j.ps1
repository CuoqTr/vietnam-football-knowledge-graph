$ErrorActionPreference='Stop'
# ASCII runtime paths avoid the Windows Java launcher issue with Vietnamese paths.
$runtimeRoot='C:\Users\Asus\.codex\visualizations\2026\11\08\01a1bb88-9ea6-72e3-84ec-b38366f60279'
$env:JAVA_HOME=Join-Path $runtimeRoot 'football-java'
$env:NEO4J_HOME=Join-Path $runtimeRoot 'football-neo4j'
& "$env:JAVA_HOME\bin\java.exe" -cp "$env:NEO4J_HOME\lib\*" "-Dbasedir=$env:NEO4J_HOME" org.neo4j.server.startup.Neo4jCommand console
