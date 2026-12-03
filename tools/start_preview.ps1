$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $taskRoot
$taskNode = (Get-Command node -ErrorAction SilentlyContinue).Source
if ($taskNode) {
    $majorVersion = [int]((& $taskNode --version) -replace '^v(\d+).*$', '$1')
    if ($majorVersion -lt 22) { $taskNode = $null }
}
if (-not $taskNode) {
    $runtime = Get-AppxPackage -Name '*CodexPrimaryRuntime*' | Sort-Object Version -Descending | Select-Object -First 1
    if ($runtime) {
        $candidate = Join-Path $runtime.InstallLocation 'dependencies\node\bin\node.exe'
        if (Test-Path -LiteralPath $candidate) { $taskNode = $candidate }
    }
}
if (-not $taskNode) { throw '需要 Node.js 22 或更高版本，请安装后重新启动。' }
$env:PORT = '8766'
try {
    $status = Invoke-RestMethod -Uri 'http://127.0.0.1:8766/api/status' -TimeoutSec 2
    if ($null -ne $status.model) {
        Start-Process 'http://localhost:8766'
        Write-Output '语伴服务已运行，已打开网页。'
        exit
    }
} catch {}
Write-Output '语伴：http://localhost:8766；关闭此窗口停止本次启动的服务。'
Start-Process 'http://localhost:8766'
& $taskNode (Join-Path $taskRoot 'server\server.mjs')
