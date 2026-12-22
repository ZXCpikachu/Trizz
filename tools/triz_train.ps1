#requires -Version 5.1
<#
.SYNOPSIS
    Локальное экспериментальное QLoRA smoke-обучение Qwen3-8B (вне TRIZ DSS).

.DESCRIPTION
    Создаёт изолированное окружение в F:\triz\.local-ai\train\venv на основе
    Python из start.cmd, устанавливает официальный PyTorch CUDA и совместимые
    transformers/peft/accelerate/bitsandbytes, проверяет GPU, скачивает
    публичную 4bit NF4 safetensors-модель unsloth/Qwen3-8B-bnb-4bit (без GGUF и
    без remote code), готовит локальный JSONL-датасет (tools/triz_dataset.py),
    запускает пробный шаг с проверкой градиентов и VRAM и короткий проход по
    нескольким примерам (tools/triz_train.py), сравнивает eval до/после,
    сохраняет только LoRA-адаптер (r=4, q_proj/v_proj последних слоёв) и
    проверяет его загрузку отдельным процессом.

    Все загрузки, кэши, модель, адаптер, журналы и временные файлы находятся
    только внутри F:\triz\.local-ai. Системные и пользовательские переменные
    среды не изменяются (переопределяются только в процессе скрипта и
    восстанавливаются в finally). Установщики, серверы, облачный инференс,
    CPU-подмена и слияние весов не используются. Это smoke-эксперимент, а не
    обученная модель.
#>
[CmdletBinding()]
param(
    [string]$ModelRepo = 'unsloth/Qwen3-8B-bnb-4bit',
    [string]$ModelRevision = '1deaf68f694c40dbce295da300851729d759b21a',
    [string]$PythonExe = '',
    [ValidateSet('Pass', 'Smoke')]
    [string]$TrainMode = 'Pass',
    [int]$Seed = 42,
    [ValidateRange(1, 100)]
    [int]$Epochs = 1,
    [ValidateRange(1, 1000)]
    [int]$MaxTrainExamples = 20,
    [ValidateRange(1, 100)]
    [int]$TrainableLayers = 2,
    [int]$LoraR = 4,
    [int]$MaxSeqLen = 384,
    [int]$MaxNewTokens = 64,
    [ValidateRange(1, 1000)]
    [int]$EvalLimit = 20,
    [int]$VerifyLimit = 3,
    [double]$LearningRate = 0.0002,
    [int]$TimeoutSeconds = 7200,
    [switch]$Offline,
    [switch]$PrepareOnly,
    [switch]$SkipInstall
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

. (Join-Path $PSScriptRoot 'triz_common.ps1')

$Prefix = 'triz-train'
$TorchVersion = '2.7.1+cu128'
$TorchIndexUrl = 'https://download.pytorch.org/whl/cu128'
$PythonPackages = @(
    'transformers==4.53.3',
    'peft==0.17.1',
    'accelerate==1.10.1',
    'bitsandbytes==0.46.1',
    'huggingface_hub==0.36.0'
)
$ExpectedModelFiles = @(
    'config.json', 'generation_config.json', 'tokenizer.json', 'tokenizer_config.json',
    'chat_template.jinja', 'added_tokens.json', 'special_tokens_map.json',
    'vocab.json', 'merges.txt', 'model.safetensors'
)
$RequiredModelFiles = @(
    'config.json', 'tokenizer.json', 'tokenizer_config.json', 'chat_template.jinja', 'model.safetensors'
)

$TrainRoot = Join-Path $AiRoot 'train'
$VenvDir = Join-Path $TrainRoot 'venv'
$VenvPython = Join-Path $VenvDir 'Scripts\python.exe'
$TrainTmpDir = Join-Path $TrainRoot 'tmp'
$TrainHomeDir = Join-Path $TrainRoot 'home'
$TrainConfigDir = Join-Path $TrainRoot 'config'
$TrainDataDir = Join-Path $TrainRoot 'data'
$TrainCacheDir = Join-Path $TrainRoot 'cache'
$TrainXdgDir = Join-Path $TrainCacheDir 'xdg'
$TrainHfDir = Join-Path $TrainCacheDir 'huggingface'
$TrainPipDir = Join-Path $TrainCacheDir 'pip'
$TrainTorchDir = Join-Path $TrainCacheDir 'torch'
$TrainCudaDir = Join-Path $TrainCacheDir 'cuda'
$TrainLogsDir = Join-Path $TrainRoot 'logs'
$TrainScriptsDir = Join-Path $TrainRoot 'scripts'
$TrainDatasetDir = Join-Path $TrainRoot 'dataset'
$TrainModelsDir = Join-Path $TrainRoot 'models'
$TrainRunsDir = Join-Path $TrainRoot 'runs'
$ModelDir = Join-Path $TrainModelsDir 'Qwen3-8B-bnb-4bit'
$MetaPath = Join-Path $MetaDir 'qwen3-8b-bnb-4bit.meta.json'
$VenvManifestPath = Join-Path $TrainRoot 'venv-manifest.json'
$LockPath = Join-Path $TrainRoot 'requirements.lock.txt'
$DatasetScript = Join-Path $PSScriptRoot 'triz_dataset.py'
$TrainScript = Join-Path $PSScriptRoot 'triz_train.py'
$GpuCheckScript = Join-Path $TrainScriptsDir 'check_gpu.py'

$extraEnvNames = @(
    'PIP_NO_INPUT', 'PIP_DISABLE_PIP_VERSION_CHECK', 'PYTHONNOUSERSITE', 'PYTHONHASHSEED',
    'TOKENIZERS_PARALLELISM', 'PYTORCH_CUDA_ALLOC_CONF', 'HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE',
    'HF_HUB_DISABLE_IMPLICIT_TOKEN', 'VIRTUAL_ENV'
)
$envNamesToRestore = @($envNames) + @($extraEnvNames)
$savedEnv = @{}
foreach ($name in $envNamesToRestore) {
    $savedEnv[$name] = [Environment]::GetEnvironmentVariable($name, [EnvironmentVariableTarget]::Process)
}

function Write-LogStep {
    param([string]$Message)
    Write-Step $Message -Prefix $Prefix
}

function Invoke-LoggedProcess {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory,
        [int]$ProcessTimeoutSeconds,
        [string]$LogPath,
        [string]$Label
    )
    Write-LogStep ("{0}..." -f $Label)
    $result = Invoke-CapturedProcess -FilePath $FilePath -Arguments $Arguments -WorkingDirectory $WorkingDirectory -TimeoutSeconds $ProcessTimeoutSeconds
    $header = "[{0}] exit={1} elapsed={2}s`n--- stdout ---`n" -f $Label, $result.ExitCode, $result.ElapsedSeconds
    $body = $header + $result.StdOut + "`n--- stderr ---`n" + $result.StdErr + "`n"
    Write-Utf8File $LogPath $body
    Write-LogStep ("{0} finished: exit={1}, {2} s, log={3}" -f $Label, $result.ExitCode, $result.ElapsedSeconds, $LogPath)
    return $result
}

function Resolve-RuntimePython {
    param([string]$RequestedPython)
    if (-not [string]::IsNullOrWhiteSpace($RequestedPython)) {
        if (-not (Test-Path -LiteralPath $RequestedPython -PathType Leaf)) {
            throw "Python executable not found: $RequestedPython"
        }
        return (Resolve-Path -LiteralPath $RequestedPython).Path
    }
    $selectorPath = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\selected-framework'
    if (-not (Test-Path -LiteralPath $selectorPath -PathType Leaf)) {
        throw "Python runtime selector from start.cmd was not found: $selectorPath"
    }
    $runtimeDir = ([IO.File]::ReadAllText($selectorPath)).Trim()
    if ([string]::IsNullOrWhiteSpace($runtimeDir)) {
        throw "Python runtime selector is empty: $selectorPath"
    }
    $runtimePython = Join-Path $runtimeDir 'dependencies\python\python.exe'
    if (-not (Test-Path -LiteralPath $runtimePython -PathType Leaf)) {
        throw "Python runtime from start.cmd was not found: $runtimePython"
    }
    return $runtimePython
}

function Initialize-Venv {
    param([string]$RuntimePython)
    if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        if (Test-Path -LiteralPath $VenvDir) {
            $existing = @(Get-ChildItem -LiteralPath $VenvDir -Force -ErrorAction SilentlyContinue)
            if ($existing.Count -gt 0) {
                throw "Incomplete existing venv directory (not deleting): $VenvDir"
            }
        }
        [void](Ensure-Directory (Join-Path $TrainRoot 'venv'))
        $log = Join-Path $TrainLogsDir 'venv-create.log'
        $result = Invoke-LoggedProcess -FilePath $RuntimePython -Arguments @('-m', 'venv', '--copies', $VenvDir) -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 600 -LogPath $log -Label 'Creating isolated venv'
        if ($result.ExitCode -ne 0) {
            throw "venv creation failed with exit code $($result.ExitCode). See $log"
        }
    }
    if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
        throw "Venv python was not created: $VenvPython"
    }
    $probe = Invoke-CapturedProcess -FilePath $VenvPython -Arguments @('-c', 'import sys, json; print(json.dumps({"prefix": sys.prefix, "version": sys.version.split()[0]}))') -WorkingDirectory $ProjectRoot -TimeoutSeconds 60
    if ($probe.ExitCode -ne 0) {
        throw "Venv python failed to start: $($probe.StdErr)"
    }
    $probeInfo = $probe.StdOut | ConvertFrom-Json
    $prefix = [string](Get-Prop $probeInfo 'prefix' '')
    if (-not $prefix.StartsWith($TrainRoot, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Venv is not isolated under .local-ai: sys.prefix=$prefix"
    }
    return $prefix
}

function Get-VenvManifestText {
    $manifest = [ordered]@{
        torch       = $TorchVersion
        torch_index = $TorchIndexUrl
        packages    = $PythonPackages
    }
    return ($manifest | ConvertTo-Json -Depth 5)
}

function Test-VenvManifest {
    if (-not (Test-Path -LiteralPath $VenvManifestPath -PathType Leaf)) { return $false }
    $current = Get-VenvManifestText
    $existing = [IO.File]::ReadAllText($VenvManifestPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    return (($existing.Trim()) -eq ($current.Trim()))
}

function Initialize-Dependencies {
    param([bool]$ForceSkipInstall)
    if (Test-VenvManifest -and -not $ForceSkipInstall) {
        Write-LogStep 'Venv manifest matches pinned versions; checking installed packages...'
        $check = Invoke-CapturedProcess -FilePath $VenvPython -Arguments @('-m', 'pip', 'check') -WorkingDirectory $ProjectRoot -TimeoutSeconds 180
        if ($check.ExitCode -eq 0) {
            Write-LogStep 'Dependencies already installed and consistent (pip check exit 0).'
            return
        }
        Write-LogStep 'pip check reported an issue; reinstalling pinned dependencies.'
    }
    if ($ForceSkipInstall) {
        Write-LogStep 'SkipInstall: checking that required packages are importable...'
        $checkCode = 'import torch, transformers, peft, accelerate, bitsandbytes; print(torch.__version__, transformers.__version__, peft.__version__, accelerate.__version__, bitsandbytes.__version__)'
        $check = Invoke-CapturedProcess -FilePath $VenvPython -Arguments @('-X', 'utf8', '-c', $checkCode) -WorkingDirectory $ProjectRoot -TimeoutSeconds 300
        if ($check.ExitCode -ne 0) {
            throw "SkipInstall was requested but dependencies are not importable: $($check.StdErr)"
        }
        Write-LogStep ("Installed versions: " + $check.StdOut.Trim())
        return
    }

    $stamp = (Get-Date).ToString('yyyyMMdd-HHmmss')
    $pipLog = Join-Path $TrainLogsDir ("pip-upgrade-$stamp.log")
    $upgrade = Invoke-LoggedProcess -FilePath $VenvPython -Arguments @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--upgrade', 'pip') -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 600 -LogPath $pipLog -Label 'Upgrading pip inside venv'
    if ($upgrade.ExitCode -ne 0) {
        throw "pip upgrade failed with exit code $($upgrade.ExitCode). See $pipLog"
    }

    $torchLog = Join-Path $TrainLogsDir ("pip-torch-$stamp.log")
    $torchArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--only-binary=:all:', ("torch==" + $TorchVersion), '--index-url', $TorchIndexUrl)
    $torchInstall = Invoke-LoggedProcess -FilePath $VenvPython -Arguments $torchArgs -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 3600 -LogPath $torchLog -Label ("Installing PyTorch CUDA " + $TorchVersion)
    if ($torchInstall.ExitCode -ne 0) {
        throw "PyTorch CUDA installation failed with exit code $($torchInstall.ExitCode). See $torchLog"
    }

    $pkgLog = Join-Path $TrainLogsDir ("pip-packages-$stamp.log")
    $pkgArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-input', '--only-binary=:all:') + $PythonPackages
    $pkgInstall = Invoke-LoggedProcess -FilePath $VenvPython -Arguments $pkgArgs -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 3600 -LogPath $pkgLog -Label 'Installing transformers, peft, accelerate, bitsandbytes, huggingface_hub'
    if ($pkgInstall.ExitCode -ne 0) {
        throw "Package installation failed with exit code $($pkgInstall.ExitCode). See $pkgLog"
    }

    $check = Invoke-CapturedProcess -FilePath $VenvPython -Arguments @('-m', 'pip', 'check') -WorkingDirectory $ProjectRoot -TimeoutSeconds 180
    Write-Utf8File (Join-Path $TrainLogsDir ("pip-check-$stamp.log")) ($check.StdOut + "`n" + $check.StdErr)
    if ($check.ExitCode -ne 0) {
        throw "pip check failed with exit code $($check.ExitCode): $($check.StdOut) $($check.StdErr)"
    }

    $freeze = Invoke-CapturedProcess -FilePath $VenvPython -Arguments @('-m', 'pip', 'freeze') -WorkingDirectory $ProjectRoot -TimeoutSeconds 120
    if ($freeze.ExitCode -ne 0) {
        throw "pip freeze failed: $($freeze.StdErr)"
    }
    Write-Utf8File $LockPath $freeze.StdOut
    Write-Utf8File $VenvManifestPath (Get-VenvManifestText)
    Write-LogStep ("Dependencies installed; lock file: " + $LockPath)
}

function Write-GpuCheckScript {
    $code = @'
import json
import sys
import time

info = {"python": sys.version.split()[0]}
try:
    import torch
    info["torch"] = torch.__version__
    info["torch_cuda"] = torch.version.cuda
    info["cuda_available"] = bool(torch.cuda.is_available())
    if not info["cuda_available"]:
        print(json.dumps(info, ensure_ascii=False))
        sys.exit(3)
    free, total = torch.cuda.mem_get_info()
    props = torch.cuda.get_device_properties(0)
    info.update({
        "device": torch.cuda.get_device_name(0),
        "compute_capability": f"{props.major}.{props.minor}",
        "total_mib": round(total / 1048576, 1),
        "free_mib": round(free / 1048576, 1),
        "bf16_supported": bool(torch.cuda.is_bf16_supported()),
    })
    import transformers, peft, accelerate, bitsandbytes
    info.update({
        "transformers": transformers.__version__,
        "peft": peft.__version__,
        "accelerate": accelerate.__version__,
        "bitsandbytes": bitsandbytes.__version__,
    })
    started = time.time()
    layer = bitsandbytes.nn.Linear4bit(64, 64, quant_type="nf4", compute_dtype=torch.bfloat16)
    layer = layer.to("cuda")
    x = torch.randn(2, 64, device="cuda", dtype=torch.bfloat16)
    y = layer(x)
    torch.cuda.synchronize()
    info["bnb_linear4bit_ok"] = list(y.shape) == [2, 64]
    info["bnb_seconds"] = round(time.time() - started, 3)
except Exception as exc:
    info["error"] = f"{type(exc).__name__}: {exc}"
    print(json.dumps(info, ensure_ascii=False))
    sys.exit(4)
print(json.dumps(info, ensure_ascii=False))
'@
    Write-Utf8File $GpuCheckScript $code
}

function Invoke-GpuCheck {
    Write-GpuCheckScript
    $log = Join-Path $TrainLogsDir 'gpu-check.log'
    $result = Invoke-CapturedProcess -FilePath $VenvPython -Arguments @('-X', 'utf8', $GpuCheckScript) -WorkingDirectory $ProjectRoot -TimeoutSeconds 300
    Write-Utf8File $log ($result.StdOut + "`n" + $result.StdErr)
    if ($result.ExitCode -ne 0) {
        throw "GPU/bitsandbytes check failed with exit code $($result.ExitCode): $($result.StdOut) $($result.StdErr). See $log"
    }
    $info = $result.StdOut | ConvertFrom-Json
    if (-not [bool](Get-Prop $info 'cuda_available' $false)) {
        throw 'CUDA is not available; CPU fallback is not allowed.'
    }
    if (-not [bool](Get-Prop $info 'bnb_linear4bit_ok' $false)) {
        throw 'bitsandbytes Linear4bit check failed on CUDA.'
    }
    Write-Utf8File (Join-Path $TrainRoot 'gpu.json') (($info | ConvertTo-Json -Depth 6) + "`n")
    Write-LogStep ("GPU: {0} ({1}), VRAM free {2}/{3} MiB, torch {4} CUDA {5}, bitsandbytes {6}" -f $info.device, $info.compute_capability, $info.free_mib, $info.total_mib, $info.torch, $info.torch_cuda, $info.bitsandbytes)
    return $info
}

function Resolve-BnbModelMeta {
    param([string]$RepoId, [string]$Revision)
    if ($RepoId -notmatch '^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$') {
        throw "Unsupported model repo id: $RepoId"
    }
    if ($Revision -notmatch '^[A-Za-z0-9._/-]+$') {
        throw "Unsupported model revision: $Revision"
    }
    $apiBase = 'https://huggingface.co/api/models/' + $RepoId
    $infoText = Get-JsonText $apiBase
    $info = $infoText | ConvertFrom-Json
    $resolvedRepoId = [string](Get-Prop $info 'id' '')
    if ($resolvedRepoId -ne $RepoId) {
        throw "Unexpected Hugging Face model id: '$resolvedRepoId'."
    }
    $commit = [string](Get-Prop $info 'sha' '')
    if ($commit -notmatch '^[0-9a-fA-F]{40}$') {
        throw 'Hugging Face metadata has no commit sha.'
    }
    if ($Revision -ne 'main' -and $Revision -ne $commit) {
        throw "Model revision '$Revision' resolved to unexpected commit '$commit'."
    }
    $treeText = Get-JsonText ($apiBase + '/tree/' + $commit)
    $tree = $treeText | ConvertFrom-Json
    $byName = @{}
    foreach ($entry in @($tree)) {
        $entryPath = [string](Get-Prop $entry 'path' '')
        if ($entryPath) { $byName[$entryPath] = $entry }
    }
    foreach ($name in $ExpectedModelFiles) {
        if (-not $byName.ContainsKey($name)) {
            throw "File $name not found in $RepoId at revision $commit."
        }
    }
    $modelEntry = $byName['model.safetensors']
    $lfs = Get-Prop $modelEntry 'lfs' $null
    if ($null -eq $lfs) {
        throw 'Hugging Face metadata has no LFS SHA-256 for model.safetensors.'
    }
    $sha = [string](Get-Prop $lfs 'oid' '')
    if ($sha -notmatch '^[0-9a-fA-F]{64}$') {
        throw 'Hugging Face metadata has no valid LFS SHA-256 for model.safetensors.'
    }
    $size = [long](Get-Prop $modelEntry 'size' 0)
    $lfsSize = [long](Get-Prop $lfs 'size' 0)
    if ($size -le 0 -or $lfsSize -ne $size) {
        throw "Invalid size metadata for model.safetensors: entry=$size lfs=$lfsSize."
    }
    $license = [string](Get-Prop (Get-Prop $info 'cardData' $null) 'license' '')
    return [pscustomobject]@{
        RepoId         = $RepoId
        Revision       = $Revision
        ResolvedCommit = $commit
        Size           = $size
        Sha256         = $sha.ToLowerInvariant()
        License        = $license
        Url            = "https://huggingface.co/$RepoId/resolve/$commit/model.safetensors"
        InfoText       = $infoText
        TreeText       = $treeText
    }
}

function Read-BnbModelMeta {
    param([string]$Path, [string]$RepoId, [string]$Revision)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Offline mode: model metadata not found: $Path"
    }
    $metaText = [IO.File]::ReadAllText($Path, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $meta = $metaText | ConvertFrom-Json
    $metaRepo = [string](Get-Prop $meta 'repo_id' '')
    if ($metaRepo -ne $RepoId) {
        throw "Model metadata in $Path is for $metaRepo, expected $RepoId."
    }
    $metaRevision = [string](Get-Prop $meta 'revision' '')
    $metaCommit = [string](Get-Prop $meta 'resolved_commit' '')
    if ($Revision -ne 'main' -and $metaRevision -ne $Revision -and $metaCommit -ne $Revision) {
        throw "Model metadata revision '$metaRevision' does not match -ModelRevision '$Revision'."
    }
    $sha = [string](Get-Prop $meta 'sha256' '')
    $size = [long](Get-Prop $meta 'size' 0)
    if ($sha -notmatch '^[0-9a-fA-F]{64}$' -or $size -le 0) {
        throw "Model metadata in $Path has invalid size or SHA-256."
    }
    return [pscustomobject]@{
        RepoId         = $metaRepo
        Revision       = $metaRevision
        ResolvedCommit = $metaCommit
        Size           = $size
        Sha256         = $sha.ToLowerInvariant()
        License        = [string](Get-Prop $meta 'license' '')
        Url            = "https://huggingface.co/$RepoId/resolve/$metaCommit/model.safetensors"
    }
}

function Assert-ModelConfig {
    param([string]$Directory)
    $configText = [IO.File]::ReadAllText((Join-Path $Directory 'config.json'), (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $config = $configText | ConvertFrom-Json
    if ($null -ne (Get-Prop $config 'auto_map' $null)) {
        throw 'Model config contains auto_map; remote code is not allowed.'
    }
    $architectures = @(Get-Prop $config 'architectures' @())
    if ($architectures -notcontains 'Qwen3ForCausalLM') {
        throw "Unexpected model architectures: $($architectures -join ', ')"
    }
    if ([string](Get-Prop $config 'model_type' '') -ne 'qwen3') {
        throw "Unexpected model_type: $([string](Get-Prop $config 'model_type' ''))"
    }
    $quant = Get-Prop $config 'quantization_config' $null
    if ($null -eq $quant) {
        throw 'Model config has no quantization_config.'
    }
    if ([string](Get-Prop $quant 'quant_method' '') -ne 'bitsandbytes') {
        throw "Unexpected quantization method: $([string](Get-Prop $quant 'quant_method' ''))"
    }
    if (-not [bool](Get-Prop $quant 'load_in_4bit' $false)) {
        throw 'Model config does not have load_in_4bit=true.'
    }
    if ([string](Get-Prop $quant 'bnb_4bit_quant_type' '') -ne 'nf4') {
        throw "Unexpected 4bit quantization type: $([string](Get-Prop $quant 'bnb_4bit_quant_type' ''))"
    }
    return $config
}

function Test-ModelSnapshot {
    param([string]$Directory, $Meta)
    foreach ($name in $ExpectedModelFiles) {
        if (-not (Test-Path -LiteralPath (Join-Path $Directory $name) -PathType Leaf)) {
            return $false
        }
    }
    $gguf = @(Get-ChildItem -LiteralPath $Directory -File -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.Name -like '*.gguf' })
    if ($gguf.Count -gt 0) {
        throw "GGUF files are not allowed in the QLoRA model directory: $Directory"
    }
    $startFile = Join-Path $Directory 'model.safetensors'
    $size = (Get-Item -LiteralPath $startFile).Length
    if ($size -ne $Meta.Size) {
        throw "Existing model.safetensors has size $size, expected $($Meta.Size). Refusing to overwrite: $startFile"
    }
    $sha = Get-Sha256 $startFile
    if ($sha -ne $Meta.Sha256) {
        throw "Existing model.safetensors has SHA-256 $sha, expected $($Meta.Sha256). Refusing to overwrite: $startFile"
    }
    [void](Assert-ModelConfig -Directory $Directory)
    return $true
}

function Initialize-Model {
    param($Meta, [bool]$IsOffline)
    $modelFile = Join-Path $ModelDir 'model.safetensors'
    if (Test-Path -LiteralPath $modelFile -PathType Leaf) {
        $existingSize = (Get-Item -LiteralPath $modelFile).Length
        if ($existingSize -ne $Meta.Size) {
            throw "Existing model.safetensors has size $existingSize, expected $($Meta.Size). Refusing to overwrite: $modelFile"
        }
        $existingSha = Get-Sha256 $modelFile
        if ($existingSha -ne $Meta.Sha256) {
            throw "Existing model.safetensors has SHA-256 $existingSha, expected $($Meta.Sha256). Refusing to overwrite: $modelFile"
        }
    }
    if (Test-ModelSnapshot -Directory $ModelDir -Meta $Meta) {
        Write-LogStep "Model snapshot already present and verified: $ModelDir"
        return
    }
    if ($IsOffline) {
        throw "Offline mode: complete verified model snapshot is missing in $ModelDir"
    }
    [void](Ensure-Directory $ModelDir)
    $log = Join-Path $TrainLogsDir ("model-download-" + (Get-Date).ToString('yyyyMMdd-HHmmss') + ".log")
    $downloadArgs = @(
        '-X', 'utf8', $TrainScript, '--mode', 'download',
        '--repo-id', $Meta.RepoId, '--revision', $Meta.ResolvedCommit,
        '--model-dir', $ModelDir, '--out-dir', (Join-Path $TrainRoot 'logs')
    )
    $result = Invoke-LoggedProcess -FilePath $VenvPython -Arguments $downloadArgs -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 7200 -LogPath $log -Label 'Downloading 4bit NF4 safetensors model'
    if ($result.ExitCode -ne 0) {
        throw "Model download failed with exit code $($result.ExitCode). See $log"
    }
    if (-not (Test-ModelSnapshot -Directory $ModelDir -Meta $Meta)) {
        throw "Model snapshot is incomplete after download: $ModelDir"
    }
    Write-LogStep ("Model verified: {0} bytes, sha256 {1}" -f $Meta.Size, $Meta.Sha256)
}

function Initialize-Dataset {
    $log = Join-Path $TrainLogsDir ("dataset-" + (Get-Date).ToString('yyyyMMdd-HHmmss') + ".log")
    $argsList = @('-X', 'utf8', $DatasetScript, '--out-dir', $TrainDatasetDir, '--eval-ratio', '0.2', '--seed', ([string]$Seed))
    $result = Invoke-LoggedProcess -FilePath $RuntimePython -Arguments $argsList -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 120 -LogPath $log -Label 'Building local JSONL dataset'
    if ($result.ExitCode -ne 0) {
        throw "Dataset build failed with exit code $($result.ExitCode). See $log"
    }
    $statsPath = Join-Path $TrainDatasetDir 'stats.json'
    if (-not (Test-Path -LiteralPath $statsPath -PathType Leaf)) {
        throw "Dataset stats not found: $statsPath"
    }
    $statsText = [IO.File]::ReadAllText($statsPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $stats = $statsText | ConvertFrom-Json
    $trainCount = [int](Get-Prop $stats 'train' 0)
    $evalCount = [int](Get-Prop $stats 'eval' 0)
    if ($trainCount -le 0 -or $evalCount -le 0) {
        throw "Dataset split is empty: train=$trainCount eval=$evalCount"
    }
    foreach ($splitName in @('train', 'eval')) {
        $splitPath = Join-Path $TrainDatasetDir ($splitName + '.jsonl')
        if (-not (Test-Path -LiteralPath $splitPath -PathType Leaf)) {
            throw "Dataset file not found: $splitPath"
        }
        $expectedHash = [string](Get-Prop $stats ($splitName + '_sha256') '')
        if ($expectedHash -notmatch '^[0-9a-fA-F]{64}$') {
            throw "Dataset stats have no valid $splitName SHA-256: $statsPath"
        }
        $actualHash = Get-Sha256 $splitPath
        if ($actualHash -ne $expectedHash) {
            throw "Dataset $splitName.jsonl SHA-256 $actualHash does not match stats $expectedHash"
        }
        Write-LogStep ("Dataset {0}.jsonl verified: sha256 {1}" -f $splitName, $actualHash)
    }
    $excludedPipe = @(Get-Prop $stats 'excluded_pipe_ids' @())
    if ($excludedPipe -contains 'R-067') {
        Write-LogStep 'Dataset excludes pipe task R-067 from train/eval.'
    }
    Write-LogStep ("Dataset ready: train={0}, eval={1}, stats={2}" -f $trainCount, $evalCount, $statsPath)
    return $stats
}

function Get-ProcessErrorText {
    param([string]$Directory)
    foreach ($name in @('oom.json', 'length_error.json', 'error.json', 'smoke_check.json')) {
        $path = Join-Path $Directory $name
        if (Test-Path -LiteralPath $path -PathType Leaf) {
            return ([IO.File]::ReadAllText($path, (New-Object System.Text.UTF8Encoding -ArgumentList $false)))
        }
    }
    return ''
}

$RuntimePython = ''
$gpuInfo = $null
$modelMeta = $null
$datasetStats = $null
$exitCode = 0
$effectiveAdapter = ''
$effectiveTrainDir = ''

try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    foreach ($dir in @(
            $AiRoot, $TrainRoot, $TrainTmpDir, $TrainHomeDir, $TrainConfigDir, $TrainDataDir,
            $TrainCacheDir, $TrainXdgDir, $TrainHfDir, (Join-Path $TrainHfDir 'hub'), $TrainPipDir,
            $TrainTorchDir, $TrainCudaDir, $TrainLogsDir, $TrainScriptsDir, $TrainDatasetDir,
            $TrainModelsDir, $TrainRunsDir, $MetaDir)) {
        [void](Ensure-Directory $dir)
    }

    $processEnv = @{
        TEMP                        = $TrainTmpDir
        TMP                         = $TrainTmpDir
        TMPDIR                      = $TrainTmpDir
        HOME                        = $TrainHomeDir
        CURL_HOME                   = $TrainHomeDir
        XDG_CACHE_HOME              = $TrainXdgDir
        XDG_CONFIG_HOME             = $TrainConfigDir
        XDG_DATA_HOME               = $TrainDataDir
        HF_HOME                     = $TrainHfDir
        HF_HUB_CACHE                = (Join-Path $TrainHfDir 'hub')
        HUGGINGFACE_HUB_CACHE       = (Join-Path $TrainHfDir 'hub')
        TRANSFORMERS_CACHE          = (Join-Path $TrainHfDir 'hub')
        HF_HUB_DISABLE_TELEMETRY    = '1'
        HF_HUB_DISABLE_IMPLICIT_TOKEN = '1'
        DO_NOT_TRACK                = '1'
        PIP_CACHE_DIR               = $TrainPipDir
        PIP_NO_INPUT                = '1'
        PIP_DISABLE_PIP_VERSION_CHECK = '1'
        TORCH_HOME                  = $TrainTorchDir
        NO_COLOR                    = '1'
        CUDA_CACHE_DISABLE          = '1'
        CUDA_CACHE_PATH             = $TrainCudaDir
        PYTHONUTF8                  = '1'
        PYTHONIOENCODING            = 'utf-8'
        PYTHONNOUSERSITE            = '1'
        PYTHONHASHSEED              = '0'
        TOKENIZERS_PARALLELISM      = 'false'
    }
    if ($Offline) {
        $processEnv['HF_HUB_OFFLINE'] = '1'
        $processEnv['TRANSFORMERS_OFFLINE'] = '1'
    } else {
        $processEnv['HF_HUB_OFFLINE'] = '0'
        $processEnv['TRANSFORMERS_OFFLINE'] = '0'
    }
    foreach ($key in $processEnv.Keys) {
        [Environment]::SetEnvironmentVariable($key, $processEnv[$key], [EnvironmentVariableTarget]::Process)
    }

    Write-LogStep "Project root: $ProjectRoot"
    Write-LogStep "Local AI root: $AiRoot"
    if ($Offline) {
        Write-LogStep 'Offline mode: installed packages, metadata and model snapshot must already exist locally.'
    }

    $RuntimePython = Resolve-RuntimePython -RequestedPython $PythonExe
    Write-LogStep "Runtime python (start.cmd): $RuntimePython"
    [void](Initialize-Venv -RuntimePython $RuntimePython)
    Write-LogStep "Isolated venv python: $VenvPython"
    Initialize-Dependencies -ForceSkipInstall:$SkipInstall
    $gpuInfo = Invoke-GpuCheck

    $curlCommand = Get-Command curl.exe -ErrorAction SilentlyContinue
    $CurlExe = ''
    if ($null -ne $curlCommand) { $CurlExe = $curlCommand.Source }

    if ($Offline) {
        $modelMeta = Read-BnbModelMeta -Path $MetaPath -RepoId $ModelRepo -Revision $ModelRevision
    } else {
        if ([string]::IsNullOrWhiteSpace($CurlExe)) {
            throw 'curl.exe was not found in PATH.'
        }
        Write-LogStep "Checking Hugging Face metadata for $ModelRepo@$ModelRevision..."
        $modelMeta = Resolve-BnbModelMeta -RepoId $ModelRepo -Revision $ModelRevision
        $metaPayload = [ordered]@{
            repo_id         = $modelMeta.RepoId
            revision        = $modelMeta.Revision
            resolved_commit = $modelMeta.ResolvedCommit
            file            = 'model.safetensors'
            size            = $modelMeta.Size
            sha256          = $modelMeta.Sha256
            url             = $modelMeta.Url
            license         = $modelMeta.License
        }
        Write-Utf8File $MetaPath ($metaPayload | ConvertTo-Json -Depth 5)
        Write-Utf8File (Join-Path $MetaDir 'qwen3-8b-bnb-4bit.model.json') $modelMeta.InfoText
        Write-Utf8File (Join-Path $MetaDir 'qwen3-8b-bnb-4bit.tree.json') $modelMeta.TreeText
    }
    Write-LogStep ("Model {0}@{1} ({2}): model.safetensors {3} bytes, sha256 {4}, license {5}" -f $modelMeta.RepoId, $modelMeta.Revision, $modelMeta.ResolvedCommit, $modelMeta.Size, $modelMeta.Sha256, $modelMeta.License)

    $drive = New-Object System.IO.DriveInfo -ArgumentList ([IO.Path]::GetPathRoot($AiRoot))
    $modelNeeded = 0
    if (-not (Test-Path -LiteralPath (Join-Path $ModelDir 'model.safetensors') -PathType Leaf)) {
        $modelNeeded = $modelMeta.Size
    }
    $requiredFree = $modelNeeded + 2147483648
    if ($drive.AvailableFreeSpace -lt $requiredFree) {
        throw ("Not enough free space on {0}: available {1} bytes, required at least {2} bytes." -f $drive.Name, $drive.AvailableFreeSpace, $requiredFree)
    }
    Initialize-Model -Meta $modelMeta -IsOffline ([bool]$Offline)
    $modelConfig = Assert-ModelConfig -Directory $ModelDir
    $totalModelLayers = [int](Get-Prop $modelConfig 'num_hidden_layers' 0)
    if ($totalModelLayers -le 0) {
        throw "Model config has invalid num_hidden_layers: $totalModelLayers"
    }
    if ($TrainableLayers -gt $totalModelLayers) {
        throw "TrainableLayers=$TrainableLayers exceeds model num_hidden_layers=$totalModelLayers"
    }
    $datasetStats = Initialize-Dataset
    $datasetTrainCount = [int](Get-Prop $datasetStats 'train' 0)
    $datasetEvalCount = [int](Get-Prop $datasetStats 'eval' 0)
    if ($MaxTrainExamples -gt $datasetTrainCount) {
        throw "MaxTrainExamples=$MaxTrainExamples exceeds train split size $datasetTrainCount"
    }
    if ($EvalLimit -gt $datasetEvalCount) {
        throw "EvalLimit=$EvalLimit exceeds eval split size $datasetEvalCount"
    }
    Write-LogStep ("Run limits: epochs={0}, max_train_examples={1}/{2}, eval_limit={3}/{4}, trainable_layers={5}/{6}, lr={7}, lora_r={8}" -f $Epochs, $MaxTrainExamples, $datasetTrainCount, $EvalLimit, $datasetEvalCount, $TrainableLayers, $totalModelLayers, $LearningRate, $LoraR)

    if ($PrepareOnly) {
        Write-LogStep 'PrepareOnly: venv, dependencies, GPU check, model snapshot and dataset are ready; training was not run.'
        Write-Output ("VENV_PYTHON=" + $VenvPython)
        Write-Output ("MODEL_DIR=" + $ModelDir)
        Write-Output ("DATASET_DIR=" + $TrainDatasetDir)
        Write-Output ("GPU=" + $gpuInfo.device)
        Write-Output ("OFFLINE=" + [bool]$Offline)
        return
    }

    if (-not (Test-Path -LiteralPath (Join-Path $TrainDatasetDir 'train.jsonl') -PathType Leaf)) {
        throw "train.jsonl not found: $TrainDatasetDir"
    }

    $runBase = 'train-' + (Get-Date).ToString('yyyyMMdd-HHmmss')
    $runId = $runBase
    $suffix = 1
    while (Test-Path -LiteralPath (Join-Path $TrainRunsDir $runId)) {
        $suffix++
        $runId = $runBase + '-' + $suffix
    }
    $runDir = Ensure-Directory (Join-Path $TrainRunsDir $runId)
    $runStartedAt = (Get-Date).ToString('o')

    $maxSeq = [Math]::Max([int]$MaxSeqLen, 1)
    $baseLayers = [Math]::Max([int]$TrainableLayers, 1)
    $plan = New-Object System.Collections.ArrayList
    [void]$plan.Add([pscustomobject]@{ Layers = $baseLayers; MaxSeqLen = $maxSeq })
    if ($baseLayers -gt 2) {
        Write-LogStep ("OOM fallback plan: layers={0} -> 2 -> 1; max_seq_len={1}." -f $baseLayers, $maxSeq)
        [void]$plan.Add([pscustomobject]@{ Layers = 2; MaxSeqLen = $maxSeq })
        [void]$plan.Add([pscustomobject]@{ Layers = 1; MaxSeqLen = $maxSeq })
    } elseif ($baseLayers -eq 2) {
        Write-LogStep ("OOM fallback plan: layers=2 -> 1; max_seq_len={0}." -f $maxSeq)
        [void]$plan.Add([pscustomobject]@{ Layers = 1; MaxSeqLen = $maxSeq })
    }

    $attemptRecords = New-Object System.Collections.ArrayList
    $trainResult = $null
    $effectivePlan = $null
    $attemptNumber = 0
    $planIndex = 0
    while ($planIndex -lt $plan.Count) {
        $currentPlan = $plan[$planIndex]
        $attemptNumber++
        $seqValue = [int]$currentPlan.MaxSeqLen
        $layersValue = [int]$currentPlan.Layers
        $attemptDir = Ensure-Directory (Join-Path $runDir ("attempt-{0}-layers-{1}-seq-{2}" -f $attemptNumber, $layersValue, $seqValue))

        $trainArgs = @(
            '-X', 'utf8', $TrainScript, '--mode', 'train',
            '--model-dir', $ModelDir,
            '--train-jsonl', (Join-Path $TrainDatasetDir 'train.jsonl'),
            '--eval-jsonl', (Join-Path $TrainDatasetDir 'eval.jsonl'),
            '--out-dir', $attemptDir,
            '--adapter-dir', (Join-Path $attemptDir 'adapter'),
            '--seed', ([string]$Seed),
            '--epochs', ([string]$Epochs),
            '--max-train', ([string]$MaxTrainExamples),
            '--trainable-layers', ([string]$layersValue),
            '--lora-r', ([string]$LoraR),
            '--lora-alpha', ([string](2 * $LoraR)),
            '--max-seq-len', ([string]$seqValue),
            '--max-new-tokens', ([string]$MaxNewTokens),
            '--lr', ([string]$LearningRate).Replace(',', '.'),
            '--eval-limit', ([string]$EvalLimit)
        )
        if ($TrainMode -eq 'Smoke') { $trainArgs += '--smoke-only' }

        $trainLog = Join-Path $attemptDir 'train.log'
        $trainResult = Invoke-LoggedProcess -FilePath $VenvPython -Arguments $trainArgs -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds $TimeoutSeconds -LogPath $trainLog -Label ("Training attempt {0} (layers={1}, max_seq_len={2}, epochs={3})" -f $attemptNumber, $layersValue, $seqValue, $Epochs)
        $record = [ordered]@{
            attempt         = $attemptNumber
            dir             = $attemptDir
            layers          = $layersValue
            max_seq_len     = $seqValue
            exit_code       = $trainResult.ExitCode
            elapsed_seconds = $trainResult.ElapsedSeconds
            log             = $trainLog
        }
        [void]$attemptRecords.Add($record)
        if ($trainResult.ExitCode -eq 0) {
            $effectivePlan = $currentPlan
            break
        }
        if ($trainResult.ExitCode -eq 66) {
            $lengthErrorPath = Join-Path $attemptDir 'length_error.json'
            if (Test-Path -LiteralPath $lengthErrorPath -PathType Leaf) {
                $lengthError = ([IO.File]::ReadAllText($lengthErrorPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))) | ConvertFrom-Json
                $required = [int](Get-Prop $lengthError 'required_seq_len' 0)
                if ($required -gt $seqValue -and $required -le 2048) {
                    Write-LogStep ("Sequence length {0} requires max_seq_len {1}; retrying without truncation." -f $seqValue, $required)
                    $currentPlan.MaxSeqLen = $required
                    continue
                }
            }
            throw ("Training rejected sequence length (exit 66); answers are never truncated. See " + (Get-ProcessErrorText $attemptDir))
        }
        if ($trainResult.ExitCode -eq 75) {
            $oomInfo = Get-ProcessErrorText $attemptDir
            Write-LogStep ("Attempt {0} ran out of GPU memory: {1}" -f $attemptNumber, $oomInfo)
            $planIndex++
            if ($planIndex -lt $plan.Count) {
                Write-LogStep ("Retrying with fewer trainable layers (no CPU fallback, no data loss): layers={0}, max_seq_len={1}." -f ([int]$plan[$planIndex].Layers), ([int]$plan[$planIndex].MaxSeqLen))
            }
            continue
        }
        throw ("Training failed with exit code {0}. Details: {1}. See {2}" -f $trainResult.ExitCode, (Get-ProcessErrorText $attemptDir), $trainLog)
    }
    if ($null -eq $trainResult -or $trainResult.ExitCode -ne 0 -or $null -eq $effectivePlan) {
        throw 'All training attempts failed (GPU memory or other error); CPU fallback and model substitution are disabled.'
    }

    $effectiveTrainDir = $attemptRecords[$attemptRecords.Count - 1].dir
    $effectiveAdapter = Join-Path $effectiveTrainDir 'adapter'
    $verifyPayload = $null
    if ($TrainMode -ne 'Smoke') {
        $verifyDir = Ensure-Directory (Join-Path $runDir 'verify')
        $verifyArgs = @(
            '-X', 'utf8', $TrainScript, '--mode', 'verify',
            '--model-dir', $ModelDir,
            '--adapter-dir', $effectiveAdapter,
            '--eval-jsonl', (Join-Path $TrainDatasetDir 'eval.jsonl'),
            '--out-dir', $verifyDir,
            '--seed', ([string]$Seed),
            '--lora-r', ([string]$LoraR),
            '--max-seq-len', ([string]$effectivePlan.MaxSeqLen),
            '--max-new-tokens', ([string]$MaxNewTokens),
            '--verify-limit', ([string]$VerifyLimit)
        )
        $verifyLog = Join-Path $verifyDir 'verify.log'
        $verifyResult = Invoke-LoggedProcess -FilePath $VenvPython -Arguments $verifyArgs -WorkingDirectory $ProjectRoot -ProcessTimeoutSeconds 3600 -LogPath $verifyLog -Label 'Verifying adapter reload'
        if ($verifyResult.ExitCode -ne 0) {
            throw "Adapter verification failed with exit code $($verifyResult.ExitCode). See $verifyLog"
        }
        $verifyPath = Join-Path $verifyDir 'verify.json'
        if (-not (Test-Path -LiteralPath $verifyPath -PathType Leaf)) {
            throw "verify.json was not produced: $verifyPath"
        }
        $verifyPayload = ([IO.File]::ReadAllText($verifyPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))) | ConvertFrom-Json
        if (-not [bool](Get-Prop $verifyPayload 'loaded' $false)) {
            throw 'Adapter verification reports loaded=false.'
        }
    }

    $attemptsJson = @()
    foreach ($item in $attemptRecords) {
        $attemptsJson += [ordered]@{
            attempt         = $item.attempt
            dir             = $item.dir
            layers          = $item.layers
            max_seq_len     = $item.max_seq_len
            exit_code       = $item.exit_code
            elapsed_seconds = $item.elapsed_seconds
            log             = $item.log
        }
    }

    $summary = [ordered]@{
        run_id                 = $runId
        started_at             = $runStartedAt
        finished_at            = (Get-Date).ToString('o')
        mode                   = $TrainMode
        offline                = [bool]$Offline
        seed                   = $Seed
        epochs                 = $Epochs
        max_train_examples     = $MaxTrainExamples
        eval_limit             = $EvalLimit
        trainable_layers_requested = $TrainableLayers
        model_layers           = $totalModelLayers
        lora_r                 = $LoraR
        lora_alpha             = 2 * $LoraR
        learning_rate          = $LearningRate
        model_repo             = $modelMeta.RepoId
        model_revision         = $modelMeta.Revision
        model_commit           = $modelMeta.ResolvedCommit
        model_sha256           = $modelMeta.Sha256
        model_size             = $modelMeta.Size
        model_license          = $modelMeta.License
        model_dir              = $ModelDir
        dataset_dir            = $TrainDatasetDir
        dataset_train          = [int](Get-Prop $datasetStats 'train' 0)
        dataset_eval           = [int](Get-Prop $datasetStats 'eval' 0)
        dataset_excluded_pipe  = @(Get-Prop $datasetStats 'excluded_pipe_ids' @())
        gpu                    = $gpuInfo
        effective_layers       = [int]$effectivePlan.Layers
        effective_max_seq_len  = [int]$effectivePlan.MaxSeqLen
        attempts               = $attemptsJson
        train_attempt_dir      = $effectiveTrainDir
        train_metrics          = (Join-Path $effectiveTrainDir 'metrics.json')
        adapter_dir            = $(if ($TrainMode -eq 'Smoke') { $null } else { $effectiveAdapter })
        verify_json            = $(if ($null -ne $verifyPayload) { Join-Path $runDir 'verify\verify.json' } else { $null })
        verify_loaded          = $(if ($null -ne $verifyPayload) { [bool](Get-Prop $verifyPayload 'loaded' $false) } else { $null })
        venv_python            = $VenvPython
        requirements_lock      = $LockPath
        note                   = 'Локальный эксперимент QLoRA; это не готовая модель, веса не сливались, гиперпараметры по eval не подбирались.'
    }
    $summaryPath = Join-Path $runDir 'summary.json'
    Write-Utf8File $summaryPath (($summary | ConvertTo-Json -Depth 12) + "`n")

    Write-LogStep ("Done in {0} s. Result directory: {1}" -f (((Get-Date) - [datetime]$runStartedAt).TotalSeconds), $runDir)
    Write-Output ("RESULT_DIR=" + $runDir)
    Write-Output ("TRAIN_METRICS=" + (Join-Path $effectiveTrainDir 'metrics.json'))
    if ($TrainMode -ne 'Smoke') { Write-Output ("ADAPTER=" + $effectiveAdapter) }
    if ($null -ne $verifyPayload) { Write-Output ("VERIFY=" + (Join-Path $runDir 'verify\verify.json')) }
    Write-Output ("SUMMARY=" + $summaryPath)
} catch {
    $exitCode = 1
    Write-Error ("[" + $Prefix + "] ERROR: " + $_.Exception.Message) -ErrorAction Continue
} finally {
    foreach ($name in $envNamesToRestore) {
        [Environment]::SetEnvironmentVariable($name, $savedEnv[$name], [EnvironmentVariableTarget]::Process)
    }
}
if ($exitCode -ne 0) { exit $exitCode }
