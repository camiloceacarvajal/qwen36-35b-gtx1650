param(
    [ValidateSet("mtp", "estable", "rapido", "cpu-moe", "auto", "custom")]
    [string]$Modo = "mtp",
    [int]$Hilos = 8,
    [int]$Contexto = 24576,
    [int]$NParalelo = 0,
    [int]$Puerto = 8090,
    [string]$Modelo = "",
    [string]$LlamaServer = "C:\IA\llama.cpp\llama-server.exe",
    [ValidateSet("on", "off", "auto")]
    [string]$Reasoning = "auto",
    [double]$PresencePenalty = 1.5,
    [string[]]$ExtraArgs = @()
)

$ErrorActionPreference = "Stop"

if (-not $Modelo) {
    $Modelo = "C:\IA\models\Qwen3.6-35B-A3B-MTP-UD-Q4_K_M.gguf"
}
if ($NParalelo -le 0) {
    $NParalelo = if ($Modo -eq "mtp") { 1 } else { 2 }
}
$Alias = "qwen3.6-35b"

if (-not (Test-Path $LlamaServer)) { throw "No existe llama-server: $LlamaServer" }
if (-not (Test-Path $Modelo)) { throw "No existe el modelo: $Modelo" }

$os = Get-CimInstance Win32_OperatingSystem
$ramLibreGB = [math]::Round($os.FreePhysicalMemory / 1MB, 2)
$commitLibreGB = [math]::Round($os.FreeVirtualMemory / 1MB, 2)
if ($commitLibreGB -lt 19) {
    Write-Warning "Commit libre actual: $commitLibreGB GB (RAM libre: $ramLibreGB GB). Si falla al cargar ('CUDA_Host' o 'cudaMalloc'), cierra apps pesadas o amplia pagefile.sys."
}

$cmdArgs = @(
    "-m", $Modelo,
    "-ngl", "99",
    "-t", "$Hilos",
    "-c", "$Contexto",
    "-fa", "on",
    "-np", "$NParalelo",
    "--kv-unified",
    "-ub", "2048",
    "--ctx-checkpoints", "32",
    "--jinja",
    "--reasoning", $Reasoning,
    "--presence-penalty", ("{0:0.0}" -f $PresencePenalty).Replace(",", "."),
    "--host", "127.0.0.1",
    "--port", "$Puerto",
    "--alias", $Alias
)

switch ($Modo) {
    "mtp" {
        # Campeon medido: 65,7-70,5 tok/s (60-63 tok/s sostenidos pensando), 1.164-1.228 tok/s lee, 7,1 s carga, 10.007 MiB VRAM
        $cmdArgs += @("--n-cpu-moe", "32", "--moe-cache-mib", "2048", "--moe-cache-cpu-share", "0.97", "--spec-type", "draft-mtp", "--spec-draft-n-max", "2")
    }
    "estable" {
        # Sin MTP, 2 slots simultaneos: 50,4 tok/s escribe | 1.381 tok/s lee | ~10,1 GB VRAM | ~6,3-6,7 GB RAM libre
        $cmdArgs += @("--n-cpu-moe", "30", "--moe-cache-mib", "2048", "--moe-cache-cpu-share", "0.97", "--load-mode", "none")
    }
    "rapido" {
        # Sin MTP, maxima velocidad bruta: 58,1 tok/s escribe | 1.171 tok/s lee | ~10,3 GB VRAM (requiere >= ~20 GB commit libre)
        if ($commitLibreGB -lt 20) {
            Write-Warning "El modo 'rapido' (34+4096) requiere ~20 GB de commit libre (actual: $commitLibreGB GB); si no arranca, usa -Modo mtp o -Modo estable."
        }
        $cmdArgs += @("--n-cpu-moe", "34", "--moe-cache-mib", "4096", "--moe-cache-cpu-share", "0.97", "--load-mode", "none")
    }
    "cpu-moe" {
        # Bajo uso de VRAM (~4,3 GB): util si necesitas la RTX 3060 para otra tarea (referencia medida con mmap: 39,5 / 862 tok/s)
        $cmdArgs += @("--cpu-moe", "--moe-cache-mib", "1024", "--moe-cache-cpu-share", "0.97", "--load-mode", "none")
    }
    "auto" {
        # Autoajuste de llama.cpp b13663 (nota: deja --moe-cache-cpu-share en 0.00 -> 29,4 / 225 tok/s)
        $cmdArgs += @("--moe-cache-fit")
    }
    "custom" {
        # Pasa las opciones MoE manualmente via -ExtraArgs
    }
}

if ($ExtraArgs.Count -gt 0) {
    $cmdArgs += $ExtraArgs
}

Write-Host "Iniciando llama-server ($Modo, -np $NParalelo, pp=$PresencePenalty, reasoning=$Reasoning) en http://127.0.0.1:$Puerto/v1 ..." -ForegroundColor Cyan
Write-Host "RAM libre: $ramLibreGB GB | Commit libre: $commitLibreGB GB | Hilos: $Hilos | Contexto: $Contexto" -ForegroundColor Gray
Write-Host "$LlamaServer $($cmdArgs -join ' ')" -ForegroundColor DarkGray

& $LlamaServer @cmdArgs
