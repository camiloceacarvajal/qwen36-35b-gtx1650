param(
    [int]$Contexto = 131072,
    [int]$Mtp = 2,
    [string]$Kv = "q4",
    [int]$Chunk = 1024,
    [int]$VramMargin = 1024,
    [int]$CacheRam = 128,
    [int]$RamMargin = 8192,
    [string]$SpecType = "suffix,ngram-cache",
    [int]$SpecDraftMax = 8,
    [bool]$PrefillCpu = $true,
    [int]$ThinkingBudget = 1024,
    [double]$PresencePenalty = 1.5,
    [int]$AutoUnload = 1800,
    [switch]$SinPensar,
    [switch]$NoWebUi,
    [string]$Addr = "127.0.0.1:8090",
    [string]$Modelo = "C:\IA\models\Qwen4-35B-A3B-UD-IQ4_XS\Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf",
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
$env:STRATA_PRELOAD_PLE = "0"

$cmdArgs = @(
    "serve",
    "--model", $Modelo,
    "--gpu",
    "--backend", "cuda",
    "--ctx", "$Contexto",
    "--kv", $Kv,
    "--chunk", "$Chunk",
    "--vram-margin", "$VramMargin",
    "--mtp", "$Mtp",
    "--cache-ram", "$CacheRam",
    "--ram-margin", "$RamMargin",
    "--jinja",
    "--addr", $Addr
)

if ($SpecType -and $SpecType -ne "none") {
    $cmdArgs += @("--spec-type", $SpecType)
    if ($SpecDraftMax -gt 0) { $cmdArgs += @("--spec-draft-n-max", "$SpecDraftMax") }
}
if ($PrefillCpu) {
    $cmdArgs += "--prefill-cpu"
}
if ($NoWebUi) {
    $cmdArgs += "--no-webui"
}

if ($ThinkingBudget -gt 0 -and -not $SinPensar) {
    $cmdArgs += @("--thinking-budget", "$ThinkingBudget")
}
if ($PresencePenalty -gt 0) {
    $cmdArgs += @("--presence-penalty", ([string]::Format([System.Globalization.CultureInfo]::InvariantCulture, "{0}", $PresencePenalty)))
}
if ($SinPensar) {
    $cmdArgs += @("--think", "false")
}
if ($AutoUnload -gt 0) {
    $cmdArgs += @("--auto-unload", "$AutoUnload")
}
if ($ExtraArgs.Count -gt 0) {
    $cmdArgs += $ExtraArgs
}

$modeloTag = Split-Path (Split-Path $Modelo -Parent) -Leaf
if ($modeloTag -eq "models") { $modeloTag = [System.IO.Path]::GetFileNameWithoutExtension($Modelo) }
Write-Host "Iniciando RustingStrata v1.9.1 ($modeloTag, ctx=$Contexto, kv=$Kv, chunk=$Chunk, vram-margin=$VramMargin, mtp=$Mtp, spec=$SpecType/$SpecDraftMax, prefill-cpu=$PrefillCpu, cache-ram=$CacheRam, ram-margin=$RamMargin, auto-unload=${AutoUnload}s) en http://$Addr/v1 ..." -ForegroundColor Cyan
Write-Host "Chat web incluido en http://$Addr/" -ForegroundColor Gray
Write-Host "$exe $($cmdArgs -join ' ')" -ForegroundColor DarkGray

& $exe @cmdArgs
