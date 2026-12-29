param(
    [int]$Contexto = 24576,
    [int]$Mtp = 2,
    [string]$Kv = "q8",
    [int]$Chunk = 2048,
    [int]$ThinkingBudget = 2048,
    [switch]$SinPensar,
    [string]$Addr = "127.0.0.1:8090",
    [string]$Modelo = "C:\IA\models\Qwen3.6-35B-A3B-MTP-UD-Q4_K_M.gguf",
    [string[]]$ExtraArgs = @()
)

$ErrorActionPreference = "Stop"

$exe = "C:\IA\rustingstrata\rustingstrata-windows-x86_64.exe"
$nvrtcBin = "C:\IA\rustingstrata\nvrtc\nvidia\cuda_nvrtc\bin"
if (-not (Test-Path $exe)) { throw "No existe RustingStrata: $exe" }
if (-not (Test-Path "$nvrtcBin\nvrtc64_120_0.dll")) { throw "No existe nvrtc64_120_0.dll en $nvrtcBin" }
if (-not (Test-Path $Modelo)) { throw "No existe el modelo: $Modelo" }

$env:PATH = "$nvrtcBin;$env:PATH"
$env:STRATA_NVRTC = "$nvrtcBin\nvrtc64_120_0.dll"

$cmdArgs = @(
    "serve",
    "--model", $Modelo,
    "--gpu",
    "--backend", "cuda",
    "--ctx", "$Contexto",
    "--kv", $Kv,
    "--chunk", "$Chunk",
    "--mtp", "$Mtp",
    "--jinja",
    "--addr", $Addr
)

if ($ThinkingBudget -gt 0 -and -not $SinPensar) {
    $cmdArgs += @("--thinking-budget", "$ThinkingBudget")
}
if ($SinPensar) {
    $cmdArgs += @("--think", "false")
}
if ($ExtraArgs.Count -gt 0) {
    $cmdArgs += $ExtraArgs
}

Write-Host "Iniciando RustingStrata v1.9.1 (Qwen3.6-35B-A3B-MTP, ctx=$Contexto, kv=$Kv, chunk=$Chunk, mtp=$Mtp) en http://$Addr/v1 ..." -ForegroundColor Cyan
Write-Host "Chat web incluido en http://$Addr/" -ForegroundColor Gray
Write-Host "$exe $($cmdArgs -join ' ')" -ForegroundColor DarkGray

& $exe @cmdArgs
