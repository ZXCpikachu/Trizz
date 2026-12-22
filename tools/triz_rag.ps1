#requires -Version 5.1
<#
.SYNOPSIS
    Воспроизводимый локальный RAG-пилот TRIZ DSS (вне приложения).

.DESCRIPTION
    Создаёт изолированное окружение .local-ai/rag/venv из Python runtime
    start.cmd, устанавливает onnxruntime/tokenizers/numpy, скачивает и
    проверяет pinned snapshot intfloat/multilingual-e5-small (CPU ONNX,
    quantized) и запускает многоэтапный анализ tools/triz_pipeline.py на уже
    скачанных llama-cli CUDA и Qwen3-8B-Q4_K_M.gguf. Все загрузки, кэши,
    временные файлы и результаты находятся только внутри F:\triz\.local-ai.
    Приложение TRIZ DSS, его зависимости, train venv и системные настройки не
    изменяются; серверы и LoRA-адаптер не используются.

.PARAMETER PrepareOnly
    Подготовить окружение и проверить модель/llama-cli без запуска анализа.

.PARAMETER Offline
    Не обращаться к сети: проверить локальные файлы, окружение и метаданные.

.PARAMETER Task
    Текст задачи. По умолчанию — вопрос о направлении воды в трубе.

.PARAMETER AnswersFile
    Файл с уточнениями пользователя для повторного анализа (UTF-8).
#>
[CmdletBinding()]
param(
    [switch]$PrepareOnly,
    [switch]$Offline,
    [string]$Task = 'Как определить направление воды в трубе, не вскрывая её?',
    [string]$AnswersFile = '',
    [ValidateSet('hybrid', 'lexical', 'semantic')]
    [string]$RetrievalMode = 'hybrid',
    [int]$MaxCards = 10,
    [int]$MaxMethods = 4,
    [int]$ContextSize = 8192,
    [int]$MaxTokens = 0,
    [int]$TimeoutSeconds = 300,
    [int]$OverallTimeoutSeconds = 2400,
    [int]$Seed = 42,
    [int]$Threads = 0,
    [double]$Temperature = 0.2,
    [switch]$NoCache
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

. (Join-Path $PSScriptRoot 'triz_common.ps1')

$Prefix = 'triz-rag'
$RagRoot = Assert-InsideAiRoot (Join-Path $AiRoot 'rag')
$VenvDir = Join-Path $RagRoot 'venv'
$RagTmp = Join-Path $RagRoot 'tmp'
$RagCache = Join-Path $RagRoot 'cache'
$RagPipCache = Join-Path $RagCache 'pip'
$RagDownloads = Join-Path $RagRoot 'downloads'
$RagMeta = Join-Path $RagRoot 'meta'
$RagModels = Join-Path $RagRoot 'models'
$RagRuns = Join-Path $RagRoot 'runs'
$RagModelDir = Join-Path $RagModels 'multilingual-e5-small'
$LlamaCli = Join-Path (Join-Path $LlamaRoot 'b13580-cuda-12.4') 'llama-cli.exe'
$LlamaDir = Join-Path $LlamaRoot 'b13580-cuda-12.4'
$QwenModel = Join-Path (Join-Path $ModelsRoot 'Qwen3-8B-GGUF') 'Qwen3-8B-Q4_K_M.gguf'

$ModelRepo = 'intfloat/multilingual-e5-small'
$ModelRevision = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
$ModelLicense = 'mit'
$ModelFiles = @(
    [pscustomobject]@{ Name = 'model_qint8_avx512_vnni.onnx'; Remote = 'onnx/model_qint8_avx512_vnni.onnx'; Size = 118346824; Sha256 = 'dd476dd0c2514e9b9be83aeb3853fac0763e0bdf4a71645407587d77c48a2d88' },
    [pscustomobject]@{ Name = 'tokenizer.json'; Remote = 'onnx/tokenizer.json'; Size = 17082730; Sha256 = '0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39' },
    [pscustomobject]@{ Name = 'tokenizer_config.json'; Remote = 'onnx/tokenizer_config.json'; Size = 443; Sha256 = 'a1d6bc8734a6f635dc158508bef000f8e2e5a759c7d92f984b2c86e5ff53425b' },
    [pscustomobject]@{ Name = 'special_tokens_map.json'; Remote = 'onnx/special_tokens_map.json'; Size = 167; Sha256 = 'd05497f1da52c5e09554c0cd874037a083e1dc1b9cfd48034d1c717f1afc07a7' },
    [pscustomobject]@{ Name = 'config.json'; Remote = 'config.json'; Size = 655; Sha256 = '69137736cab8b8903a07fe8afaafdda25aac55415a12a55d1bffa9f581abf959' }
)
$PipPackages = @('onnxruntime==1.20.1', 'tokenizers==0.21.1', 'numpy==2.2.1')

$envNamesLocal = @($envNames) + @('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'PYTHONNOUSERSITE')
$savedEnv = @{}
foreach ($name in $envNamesLocal) {
    $savedEnv[$name] = [Environment]::GetEnvironmentVariable($name, [EnvironmentVariableTarget]::Process)
}
$exitCode = 0
try {
    foreach ($dir in @($RagRoot, $RagTmp, $RagCache, $RagPipCache, $RagDownloads, $RagMeta, $RagModels, $RagModelDir, $RagRuns,
            (Join-Path $RagCache 'huggingface'), (Join-Path $RagCache 'llama'), (Join-Path $RagCache 'torch'), (Join-Path $RagCache 'xdg'), (Join-Path $RagCache 'cuda'))) {
        Ensure-Directory $dir | Out-Null
    }

    $processEnv = @{
        TEMP                      = $RagTmp
        TMP                       = $RagTmp
        TMPDIR                    = $RagTmp
        HOME                      = (Join-Path $RagRoot 'home')
        CURL_HOME                 = (Join-Path $RagRoot 'home')
        XDG_CACHE_HOME            = (Join-Path $RagCache 'xdg')
        XDG_CONFIG_HOME           = (Join-Path $RagRoot 'config')
        XDG_DATA_HOME             = (Join-Path $RagRoot 'data')
        HF_HOME                   = (Join-Path $RagCache 'huggingface')
        HF_HUB_CACHE              = (Join-Path $RagCache 'huggingface\hub')
        HUGGINGFACE_HUB_CACHE     = (Join-Path $RagCache 'huggingface\hub')
        TRANSFORMERS_CACHE        = (Join-Path $RagCache 'huggingface\hub')
        HF_HUB_DISABLE_TELEMETRY  = '1'
        DO_NOT_TRACK              = '1'
        LLAMA_CACHE               = (Join-Path $RagCache 'llama')
        PIP_CACHE_DIR             = $RagPipCache
        TORCH_HOME                = (Join-Path $RagCache 'torch')
        NO_COLOR                  = '1'
        CUDA_CACHE_DISABLE        = '1'
        CUDA_CACHE_PATH           = (Join-Path $RagCache 'cuda')
        PYTHONUTF8                = '1'
        PYTHONIOENCODING          = 'utf-8'
        PYTHONNOUSERSITE          = '1'
    }
    if ($Offline) {
        $processEnv['HF_HUB_OFFLINE'] = '1'
        $processEnv['TRANSFORMERS_OFFLINE'] = '1'
    }
    foreach ($key in $processEnv.Keys) {
        [Environment]::SetEnvironmentVariable($key, $processEnv[$key], [EnvironmentVariableTarget]::Process)
    }

    if ($Threads -le 0) {
        $Threads = [Math]::Max(1, [Math]::Min(8, [Environment]::ProcessorCount))
    }

    Write-Step "Project root: $ProjectRoot" -Prefix $Prefix
    Write-Step "Local RAG root: $RagRoot" -Prefix $Prefix
    if ($Offline) {
        Write-Step 'Offline mode: no network requests are made.' -Prefix $Prefix
    }

    # 1. Python runtime из start.cmd.
    $selectorPath = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\selected-framework'
    if (-not (Test-Path -LiteralPath $selectorPath -PathType Leaf)) {
        throw "Python runtime selector from start.cmd was not found: $selectorPath"
    }
    $runtimeDir = ([IO.File]::ReadAllText($selectorPath)).Trim()
    if ([string]::IsNullOrWhiteSpace($runtimeDir)) {
        throw "Python runtime selector is empty: $selectorPath"
    }
    $basePython = Join-Path $runtimeDir 'dependencies\python\python.exe'
    if (-not (Test-Path -LiteralPath $basePython -PathType Leaf)) {
        throw "Python runtime from start.cmd was not found: $basePython"
    }
    $venvPython = Join-Path $VenvDir 'Scripts\python.exe'

    function Test-VenvPython {
        param([string]$PythonPath)
        if (-not (Test-Path -LiteralPath $PythonPath -PathType Leaf)) { return $false }
        try {
            $check = Invoke-CapturedProcess -FilePath $PythonPath -Arguments @('-c', 'import sys; print(sys.version)') -WorkingDirectory $RagRoot -TimeoutSeconds 30
            return ($check.ExitCode -eq 0)
        } catch {
            return $false
        }
    }

    function Test-RagPackages {
        param([string]$PythonPath)
        if (-not (Test-Path -LiteralPath $PythonPath -PathType Leaf)) { return $false }
        try {
            $check = Invoke-CapturedProcess -FilePath $PythonPath -Arguments @('-c', 'import numpy, onnxruntime, tokenizers; print(numpy.__version__, onnxruntime.__version__, tokenizers.__version__)') -WorkingDirectory $RagRoot -TimeoutSeconds 60
            return ($check.ExitCode -eq 0)
        } catch {
            return $false
        }
    }

    if (-not (Test-VenvPython $venvPython)) {
        if ($Offline) {
            throw "Offline mode: working venv not found at $venvPython. Run tools/triz_rag.ps1 -PrepareOnly once without -Offline."
        }
        if (Test-Path -LiteralPath $VenvDir) {
            Write-Step 'Removing broken venv inside .local-ai/rag/venv...' -Prefix $Prefix
            Remove-Item -LiteralPath $VenvDir -Recurse -Force
        }
        Write-Step "Creating isolated venv from start.cmd Python: $VenvDir" -Prefix $Prefix
        $venvCreate = Invoke-CapturedProcess -FilePath $basePython -Arguments @('-m', 'venv', $VenvDir) -WorkingDirectory $ProjectRoot -TimeoutSeconds 300
        if ($venvCreate.ExitCode -ne 0) {
            throw "venv creation failed with code $($venvCreate.ExitCode): $($venvCreate.StdErr)"
        }
    }

    if (-not (Test-RagPackages $venvPython)) {
        if ($Offline) {
            throw "Offline mode: required packages are not installed in $venvPython (onnxruntime==1.20.1, tokenizers==0.21.1, numpy==2.2.1)."
        }
        Write-Step ("Installing pinned packages into isolated venv: " + ($PipPackages -join ', ')) -Prefix $Prefix
        $pipArgs = @('-m', 'pip', 'install', '--disable-pip-version-check', '--no-warn-script-location') + $PipPackages
        $pipResult = Invoke-CapturedProcess -FilePath $venvPython -Arguments $pipArgs -WorkingDirectory $ProjectRoot -TimeoutSeconds 900
        Write-Utf8File (Join-Path $RagRoot 'logs\pip-install.log') ($pipResult.StdOut + "`n" + $pipResult.StdErr)
        if ($pipResult.ExitCode -ne 0) {
            throw "pip install failed with code $($pipResult.ExitCode). See $RagRoot\logs\pip-install.log"
        }
        if (-not (Test-RagPackages $venvPython)) {
            throw 'Packages were installed but import check failed.'
        }
    }
    $versionCheck = Invoke-CapturedProcess -FilePath $venvPython -Arguments @('-c', 'import sys, numpy, onnxruntime, tokenizers; print(sys.version.split()[0], numpy.__version__, onnxruntime.__version__, tokenizers.__version__)') -WorkingDirectory $RagRoot -TimeoutSeconds 60
    $versionsText = ($versionCheck.StdOut + $versionCheck.StdErr).Trim()
    Write-Step "Venv ready: $versionsText" -Prefix $Prefix
    $freeze = Invoke-CapturedProcess -FilePath $venvPython -Arguments @('-m', 'pip', 'freeze', '--disable-pip-version-check') -WorkingDirectory $RagRoot -TimeoutSeconds 60
    Write-Utf8File (Join-Path $RagRoot 'requirements.lock.txt') ($freeze.StdOut)
    $venvManifest = [ordered]@{
        base_python      = $basePython
        base_runtime     = $runtimeDir
        venv_python      = $venvPython
        packages         = $PipPackages
        versions         = $versionsText
        python_version   = [string]$versionsText.Split(' ')[0]
        offline          = [bool]$Offline
        created_or_check = (Get-Date).ToString('o')
    }
    Write-Utf8File (Join-Path $RagRoot 'venv-manifest.json') ($venvManifest | ConvertTo-Json -Depth 5)

    # 2. Pinned snapshot intfloat/multilingual-e5-small (CPU ONNX, quantized).
    $curlExe = ''
    if (-not $Offline) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $curlCommand = Get-Command curl.exe -ErrorAction SilentlyContinue
        if ($null -eq $curlCommand) {
            throw 'curl.exe was not found in PATH. Windows 10/11 curl.exe is required for downloads.'
        }
        $curlExe = $curlCommand.Source
        if (-not (Test-Path -LiteralPath $curlExe -PathType Leaf)) {
            throw "curl.exe path not found: $curlExe"
        }
    }

    $fileMeta = @()
    foreach ($file in $ModelFiles) {
        $uri = "https://huggingface.co/$ModelRepo/resolve/$ModelRevision/$($file.Remote)"
        $finalPath = Assert-InsideAiRoot (Join-Path $RagModelDir $file.Name)
        $download = Get-VerifiedDownload -Uri $uri -FinalPath $finalPath -ExpectedSize $file.Size -ExpectedSha256 $file.Sha256 -Label ("e5 model " + $file.Name) -CurlExe $curlExe -Offline:$Offline
        $fileMeta += [ordered]@{
            name    = $file.Name
            remote  = $file.Remote
            size    = $download.Size
            sha256  = $download.Sha256
            url     = $uri
            downloaded = [bool]$download.Downloaded
        }
    }
    $modelMeta = [ordered]@{
        repo_id   = $ModelRepo
        revision  = $ModelRevision
        license   = $ModelLicense
        model_id  = 'intfloat/multilingual-e5-small'
        files     = $fileMeta
        offline   = [bool]$Offline
        verified_at = (Get-Date).ToString('o')
    }
    Write-Utf8File (Join-Path $RagMeta 'multilingual-e5-small.meta.json') ($modelMeta | ConvertTo-Json -Depth 8)
    $fileSummary = (@($fileMeta | ForEach-Object { $_.name + '=' + $_.size + 'B/' + $_.sha256.Substring(0, 12) }) -join '; ')
    Write-Step ("e5 model verified: " + $fileSummary) -Prefix $Prefix

    # 3. Уже скачанные llama-cli CUDA и Qwen3-8B-Q4_K_M.gguf из пилота tools/triz_8b.ps1.
    if (-not (Test-Path -LiteralPath $LlamaCli -PathType Leaf)) {
        throw "llama-cli CUDA not found: $LlamaCli. Run tools/triz_8b.ps1 -PrepareOnly first."
    }
    foreach ($pattern in @('ggml-cuda*.dll', 'cudart64_*.dll', 'cublas64_*.dll')) {
        $dlls = @(Get-ChildItem -LiteralPath $LlamaDir -Filter $pattern -File -ErrorAction SilentlyContinue)
        if ($dlls.Count -eq 0) {
            throw "Required CUDA file not found in $LlamaDir matching $pattern"
        }
    }
    if (-not (Test-Path -LiteralPath $QwenModel -PathType Leaf)) {
        throw "Qwen3-8B GGUF not found: $QwenModel. Run tools/triz_8b.ps1 -PrepareOnly first."
    }
    $qwenMetaPath = Join-Path $MetaDir 'qwen3-8b-q4_k_m.meta.json'
    if (-not (Test-Path -LiteralPath $qwenMetaPath -PathType Leaf)) {
        throw "Qwen3-8B metadata not found: $qwenMetaPath. Run tools/triz_8b.ps1 -PrepareOnly first."
    }
    $qwenMeta = ([IO.File]::ReadAllText($qwenMetaPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))) | ConvertFrom-Json
    $qwenSize = [long](Get-Prop $qwenMeta 'size' 0)
    $qwenSha = ([string](Get-Prop $qwenMeta 'sha256' '')).ToLowerInvariant()
    $actualQwenSize = (Get-Item -LiteralPath $QwenModel).Length
    if ($actualQwenSize -ne $qwenSize) {
        throw "Qwen3-8B size mismatch: got $actualQwenSize, expected $qwenSize ($QwenModel)"
    }
    $actualQwenSha = Get-Sha256 $QwenModel
    if ($actualQwenSha -ne $qwenSha) {
        throw "Qwen3-8B SHA-256 mismatch: got $actualQwenSha, expected $qwenSha"
    }
    Write-Step "Qwen3-8B verified: $actualQwenSize bytes, sha256 $($actualQwenSha.Substring(0, 12))..." -Prefix $Prefix

    if ($PrepareOnly) {
        Write-Step 'PrepareOnly: venv, model snapshot and llama-cli/model verified; analysis was not run.' -Prefix $Prefix
        Write-Output ("VENV_PYTHON=" + $venvPython)
        Write-Output ("MODEL_DIR=" + $RagModelDir)
        Write-Output ("LLAMA_CLI=" + $LlamaCli)
        Write-Output ("MODEL=" + $QwenModel)
        Write-Output ("OFFLINE=" + [bool]$Offline)
        return
    }

    $pipelineScript = Join-Path $PSScriptRoot 'triz_pipeline.py'
    if (-not (Test-Path -LiteralPath $pipelineScript -PathType Leaf)) {
        throw "Pipeline script not found: $pipelineScript"
    }
    if (-not [string]::IsNullOrWhiteSpace($AnswersFile)) {
        $answersFull = [IO.Path]::GetFullPath($AnswersFile)
        if (-not (Test-Path -LiteralPath $answersFull -PathType Leaf)) {
            throw "Answers file not found: $answersFull"
        }
        $AnswersFile = $answersFull
    }

    $pipelineArgs = @(
        '-X', 'utf8', $pipelineScript,
        '--task', $Task,
        '--retrieval-mode', $RetrievalMode,
        '--max-cards', ([string]$MaxCards),
        '--max-methods', ([string]$MaxMethods),
        '--model', $QwenModel,
        '--llama-cli', $LlamaCli,
        '--model-dir', $RagModelDir,
        '--cache-dir', $RagCache,
        '--runs-dir', $RagRuns,
        '--context-size', ([string]$ContextSize),
        '--max-tokens', ([string]$MaxTokens),
        '--timeout', ([string]$TimeoutSeconds),
        '--seed', ([string]$Seed),
        '--threads', ([string]$Threads),
        '--temperature', ([string]$Temperature),
        '--offline'
    )
    if (-not [string]::IsNullOrWhiteSpace($AnswersFile)) {
        $pipelineArgs += @('--answers-file', $AnswersFile)
    }
    if ($NoCache) {
        $pipelineArgs += '--no-cache'
    }

    Write-Step ("Запуск pipeline: mode=$RetrievalMode, max_cards=$MaxCards, max_methods=$MaxMethods, context=$ContextSize, timeout=$TimeoutSeconds s") -Prefix $Prefix
    $run = Invoke-CapturedProcess -FilePath $venvPython -Arguments $pipelineArgs -WorkingDirectory $ProjectRoot -TimeoutSeconds $OverallTimeoutSeconds
    if ($run.StdOut) { Write-Output $run.StdOut.TrimEnd() }
    if ($run.StdErr) { Write-Host $run.StdErr.TrimEnd() }
    if ($run.ExitCode -ne 0) {
        throw "triz_pipeline.py exited with code $($run.ExitCode). See pipeline error above and .local-ai/rag/runs."
    }
    Write-Step ("Done in {0} s." -f $run.ElapsedSeconds) -Prefix $Prefix
} catch {
    $exitCode = 1
    Write-Error ("[" + $Prefix + "] ERROR: " + $_.Exception.Message)
} finally {
    foreach ($name in $envNamesLocal) {
        [Environment]::SetEnvironmentVariable($name, $savedEnv[$name], [EnvironmentVariableTarget]::Process)
    }
}
if ($exitCode -ne 0) { exit $exitCode }
