#requires -Version 5.1
<#
.SYNOPSIS
    Локальный экспериментальный пилот с llama.cpp CUDA и Qwen3-8B-GGUF.

.DESCRIPTION
    Скачивает официальную сборку llama.cpp для Windows x64 CUDA 12.4 и
    официальный cudart той же сборки с GitHub, модель Qwen/Qwen3-8B-GGUF
    Q4_K_M с Hugging Face, проверяет SHA-256 по метаданным и запускает
    llama-cli на GPU с отключённым дисковым кэшем CUDA (CUDA_CACHE_DISABLE=1).
    Все загрузки, кэши, временные файлы и результаты находятся только внутри
    F:\triz\.local-ai. Приложение TRIZ DSS, системные настройки и серверы не
    используются, облачный инференс не применяется.

    Пилот сравнивает два последовательных запуска на одной задаче: без
    локальных выдержек и с выдержками из tools/triz_context.py (кандидаты по
    словам задачи, не подтверждение применимости). Повторный запуск с -Offline
    не обращается к сети и использует проверенные локальные файлы и метаданные.
    При нехватке видеопамяти число слоёв на GPU автоматически уменьшается.
#>
[CmdletBinding()]
param(
    [string]$LlamaTag = 'b13580',
    [string]$CudaFlavor = '12.4',
    [string]$ModelRevision = '7c41481f57cb95916b40956ab2f0b139b296d974',
    [int]$MaxTokens = 1400,
    [int]$ContextSize = 6144,
    [int]$GpuLayers = 99,
    [int]$MaxRules = 5,
    [int]$MaxEffects = 5,
    [int]$MaxPrinciples = 3,
    [int]$Threads = 0,
    [int]$Seed = 42,
    [int]$TimeoutSeconds = 1200,
    [ValidateSet('Both', 'Baseline', 'Context')]
    [string]$Mode = 'Both',
    [switch]$Offline,
    [switch]$PrepareOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

. (Join-Path $PSScriptRoot 'triz_common.ps1')

$Prefix = 'triz-8b'

function ConvertTo-ValidatedAsset {
    param(
        $Raw,
        [string]$ExpectedName,
        [string]$ExpectedUrl,
        [string]$Label
    )
    if ($null -eq $Raw) { throw "Missing metadata for $Label." }
    $name = [string](Get-Prop $Raw 'name' '')
    if ($name -ne $ExpectedName) {
        throw "Unexpected $Label asset name '$name'; expected '$ExpectedName'."
    }
    $digest = [string](Get-Prop $Raw 'digest' '')
    if ($digest -match '^sha256:([0-9a-fA-F]{64})$') {
        $sha = $Matches[1].ToLowerInvariant()
    } else {
        $sha = [string](Get-Prop $Raw 'sha256' '')
        if ($sha -notmatch '^[0-9a-fA-F]{64}$') {
            throw "Metadata has no valid SHA-256 for $Label ($name); refusing an unverified download."
        }
        $sha = $sha.ToLowerInvariant()
    }
    $size = [long](Get-Prop $Raw 'size' 0)
    if ($size -le 0) { throw "Invalid size for $Label ($name)." }
    $url = [string](Get-Prop $Raw 'browser_download_url' '')
    if ([string]::IsNullOrEmpty($url)) {
        $url = [string](Get-Prop $Raw 'url' '')
    }
    if ($url -ne $ExpectedUrl) {
        throw "Unexpected download URL for $Label`: $url"
    }
    return [pscustomobject]@{ Name = $name; Size = $size; Sha256 = $sha; Url = $url }
}

function Resolve-LlamaCudaRelease {
    param([string]$Tag, [string]$Flavor)
    if ($Tag -notmatch '^b\d+$') {
        throw "Unsupported -LlamaTag '$Tag': expected b<digits>."
    }
    if ($Flavor -notmatch '^\d+\.\d+$') {
        throw "Unsupported -CudaFlavor '$Flavor': expected a version like 12.4."
    }
    $releaseText = Get-JsonText ("https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/" + $Tag)
    $release = $releaseText | ConvertFrom-Json
    $tagName = [string](Get-Prop $release 'tag_name' '')
    if ($tagName -ne $Tag) {
        throw "Unexpected llama.cpp release tag '$tagName' for $Tag."
    }
    $llamaName = "llama-$Tag-bin-win-cuda-$Flavor-x64.zip"
    $cudartName = "cudart-llama-bin-win-cuda-$Flavor-x64.zip"
    $llamaRaw = @($release.assets) | Where-Object { $_.name -eq $llamaName } | Select-Object -First 1
    $cudartRaw = @($release.assets) | Where-Object { $_.name -eq $cudartName } | Select-Object -First 1
    if ($null -eq $llamaRaw) { throw "Release $Tag does not contain asset $llamaName." }
    if ($null -eq $cudartRaw) { throw "Release $Tag does not contain asset $cudartName." }
    $llamaAsset = ConvertTo-ValidatedAsset -Raw $llamaRaw -ExpectedName $llamaName -ExpectedUrl ("https://github.com/ggml-org/llama.cpp/releases/download/$Tag/$llamaName") -Label 'llama.cpp CUDA archive'
    $cudartAsset = ConvertTo-ValidatedAsset -Raw $cudartRaw -ExpectedName $cudartName -ExpectedUrl ("https://github.com/ggml-org/llama.cpp/releases/download/$Tag/$cudartName") -Label 'llama.cpp CUDA runtime archive'
    return [pscustomobject]@{
        Tag         = $Tag
        CudaFlavor  = $Flavor
        PublishedAt = [string](Get-Prop $release 'published_at' '')
        Llama       = $llamaAsset
        Cudart      = $cudartAsset
        ReleaseText = $releaseText
    }
}

function Read-LlamaCudaMeta {
    param([string]$Path, [string]$Tag, [string]$Flavor)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Offline mode: metadata file not found: $Path"
    }
    $metaText = [IO.File]::ReadAllText($Path, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $meta = $metaText | ConvertFrom-Json
    if ([string](Get-Prop $meta 'tag' '') -ne $Tag -or [string](Get-Prop $meta 'cuda_flavor' '') -ne $Flavor) {
        throw "Metadata in $Path does not match -LlamaTag $Tag -CudaFlavor $Flavor."
    }
    $llamaName = "llama-$Tag-bin-win-cuda-$Flavor-x64.zip"
    $cudartName = "cudart-llama-bin-win-cuda-$Flavor-x64.zip"
    $llamaAsset = ConvertTo-ValidatedAsset -Raw (Get-Prop $meta 'llama' $null) -ExpectedName $llamaName -ExpectedUrl ("https://github.com/ggml-org/llama.cpp/releases/download/$Tag/$llamaName") -Label 'llama.cpp CUDA archive'
    $cudartAsset = ConvertTo-ValidatedAsset -Raw (Get-Prop $meta 'cudart' $null) -ExpectedName $cudartName -ExpectedUrl ("https://github.com/ggml-org/llama.cpp/releases/download/$Tag/$cudartName") -Label 'llama.cpp CUDA runtime archive'
    return [pscustomobject]@{
        Tag        = $Tag
        CudaFlavor = $Flavor
        Llama      = $llamaAsset
        Cudart     = $cudartAsset
    }
}

function Read-HfModelMeta {
    param([string]$Path, [string]$Revision)
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) {
        throw "Offline mode: metadata file not found: $Path"
    }
    $metaText = [IO.File]::ReadAllText($Path, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $meta = $metaText | ConvertFrom-Json
    $repoId = [string](Get-Prop $meta 'repo_id' '')
    $fileName = [string](Get-Prop $meta 'file' '')
    if ($repoId -ne 'Qwen/Qwen3-8B-GGUF' -or $fileName -ne 'Qwen3-8B-Q4_K_M.gguf') {
        throw "Unexpected model metadata in $Path`: $repoId/$fileName."
    }
    $resolvedRevision = [string](Get-Prop $meta 'revision' '')
    $resolvedCommit = [string](Get-Prop $meta 'resolved_commit' '')
    if ($Revision -ne 'main' -and $resolvedRevision -ne $Revision -and $resolvedCommit -ne $Revision) {
        throw "Model metadata revision '$resolvedRevision' does not match -ModelRevision '$Revision'."
    }
    $sha = [string](Get-Prop $meta 'sha256' '')
    if ($sha -notmatch '^[0-9a-fA-F]{64}$') {
        throw "Model metadata has no valid SHA-256 in $Path."
    }
    $size = [long](Get-Prop $meta 'size' 0)
    if ($size -le 0) { throw "Model metadata has invalid size in $Path." }
    $url = "https://huggingface.co/Qwen/Qwen3-8B-GGUF/resolve/$resolvedRevision/$fileName"
    return [pscustomobject]@{
        RepoId         = $repoId
        FileName       = $fileName
        Revision       = $resolvedRevision
        ResolvedCommit = $resolvedCommit
        Size           = $size
        Sha256         = $sha.ToLowerInvariant()
        Url            = $url
        License        = [string](Get-Prop $meta 'license' '')
    }
}

function Find-OomInLog {
    param([int]$ExitCode, [string]$LogText)
    if ($ExitCode -eq 0) { return $false }
    return ($LogText -match '(?i)(out of memory|cudaMalloc|failed to allocate|unable to allocate|alloc[a-z_ ]*failed|ggml_backend_cuda_buffer_type_alloc_buffer.*fail)')
}

$envNamesToRestore = $envNames
$savedEnv = @{}
foreach ($name in $envNamesToRestore) {
    $savedEnv[$name] = [Environment]::GetEnvironmentVariable($name, [EnvironmentVariableTarget]::Process)
}
$exitCode = 0
try {
    foreach ($dir in @($AiRoot, $TmpDir, $HomeDir, $CacheDir, $ConfigDir, $DataDir, $DownloadsDir, $LlamaRoot, $ModelsRoot, $MetaDir, $ResultsRoot,
            (Join-Path $CacheDir 'huggingface'), (Join-Path $CacheDir 'llama'), (Join-Path $CacheDir 'pip'), (Join-Path $CacheDir 'torch'), (Join-Path $CacheDir 'xdg'))) {
        Ensure-Directory $dir | Out-Null
    }

    $processEnv = @{
        TEMP                   = $TmpDir
        TMP                    = $TmpDir
        TMPDIR                 = $TmpDir
        HOME                   = $HomeDir
        CURL_HOME              = $HomeDir
        XDG_CACHE_HOME         = (Join-Path $CacheDir 'xdg')
        XDG_CONFIG_HOME        = $ConfigDir
        XDG_DATA_HOME          = $DataDir
        HF_HOME                = (Join-Path $CacheDir 'huggingface')
        HF_HUB_CACHE           = (Join-Path $CacheDir 'huggingface\hub')
        HUGGINGFACE_HUB_CACHE  = (Join-Path $CacheDir 'huggingface\hub')
        TRANSFORMERS_CACHE     = (Join-Path $CacheDir 'huggingface\hub')
        HF_HUB_DISABLE_TELEMETRY = '1'
        DO_NOT_TRACK           = '1'
        LLAMA_CACHE            = (Join-Path $CacheDir 'llama')
        PIP_CACHE_DIR          = (Join-Path $CacheDir 'pip')
        TORCH_HOME             = (Join-Path $CacheDir 'torch')
        NO_COLOR               = '1'
        CUDA_CACHE_DISABLE     = '1'
        CUDA_CACHE_PATH        = $CudaCacheDir
        PYTHONUTF8             = '1'
        PYTHONIOENCODING       = 'utf-8'
    }
    foreach ($key in $processEnv.Keys) {
        [Environment]::SetEnvironmentVariable($key, $processEnv[$key], [EnvironmentVariableTarget]::Process)
    }

    if ($Threads -le 0) {
        $Threads = [Math]::Max(1, [Math]::Min(8, [Environment]::ProcessorCount))
    }

    Write-Step "Project root: $ProjectRoot" -Prefix $Prefix
    Write-Step "Local AI root: $AiRoot" -Prefix $Prefix
    if ($Offline) {
        Write-Step 'Offline mode: metadata is read from .local-ai/meta; no network requests are made.' -Prefix $Prefix
    }

    $llamaMetaPath = Join-Path $MetaDir ("llama-" + $LlamaTag + '-cuda-' + $CudaFlavor + '.meta.json')
    $modelMetaPath = Join-Path $MetaDir 'qwen3-8b-q4_k_m.meta.json'
    $CurlExe = ''

    if ($Offline) {
        $llama = Read-LlamaCudaMeta -Path $llamaMetaPath -Tag $LlamaTag -Flavor $CudaFlavor
        $model = Read-HfModelMeta -Path $modelMetaPath -Revision $ModelRevision
    } else {
        [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
        $curlCommand = Get-Command curl.exe -ErrorAction SilentlyContinue
        if ($null -eq $curlCommand) {
            throw 'curl.exe was not found in PATH. Windows 10/11 curl.exe is required for downloads.'
        }
        $CurlExe = $curlCommand.Source
        if (-not (Test-Path -LiteralPath $CurlExe -PathType Leaf)) {
            throw "curl.exe path not found: $CurlExe"
        }

        Write-Step 'Checking llama.cpp CUDA release metadata on GitHub...' -Prefix $Prefix
        $release = Resolve-LlamaCudaRelease -Tag $LlamaTag -Flavor $CudaFlavor
        $llamaMeta = [ordered]@{
            tag           = $LlamaTag
            cuda_flavor   = $CudaFlavor
            published_at  = $release.PublishedAt
            llama         = [ordered]@{ name = $release.Llama.Name; size = $release.Llama.Size; sha256 = $release.Llama.Sha256; url = $release.Llama.Url }
            cudart        = [ordered]@{ name = $release.Cudart.Name; size = $release.Cudart.Size; sha256 = $release.Cudart.Sha256; url = $release.Cudart.Url }
        }
        Write-Utf8File $llamaMetaPath ($llamaMeta | ConvertTo-Json -Depth 6)
        $llama = [pscustomobject]@{ Tag = $LlamaTag; CudaFlavor = $CudaFlavor; Llama = $release.Llama; Cudart = $release.Cudart }

        Write-Step 'Checking Qwen/Qwen3-8B-GGUF metadata on Hugging Face...' -Prefix $Prefix
        $model = Resolve-HfModel -Revision $ModelRevision -RepoId 'Qwen/Qwen3-8B-GGUF' -FileName 'Qwen3-8B-Q4_K_M.gguf'
        Write-Utf8File (Join-Path $MetaDir 'qwen3-8b-gguf.model.json') $model.InfoText
        Write-Utf8File (Join-Path $MetaDir 'qwen3-8b-gguf.tree.json') $model.TreeText
        $modelMeta = [ordered]@{
            repo_id         = $model.RepoId
            revision        = $model.Revision
            resolved_commit = $model.ResolvedCommit
            file            = $model.FileName
            size            = $model.Size
            sha256          = $model.Sha256
            url             = $model.Url
            license         = $model.License
        }
        Write-Utf8File $modelMetaPath ($modelMeta | ConvertTo-Json -Depth 5)
    }

    Write-Step ("llama.cpp {0} CUDA {1}: archive {2} bytes sha256 {3}; cudart {4} bytes sha256 {5}" -f $LlamaTag, $CudaFlavor, $llama.Llama.Size, $llama.Llama.Sha256, $llama.Cudart.Size, $llama.Cudart.Sha256) -Prefix $Prefix
    Write-Step ("Model {0}@{1} ({2}): {3} bytes, sha256 {4}" -f $model.RepoId, $model.Revision, $model.ResolvedCommit, $model.Size, $model.Sha256) -Prefix $Prefix

    $drive = New-Object System.IO.DriveInfo -ArgumentList ([IO.Path]::GetPathRoot($AiRoot))
    $llamaArchivePath = Join-Path $DownloadsDir $llama.Llama.Name
    $cudartArchivePath = Join-Path $DownloadsDir $llama.Cudart.Name
    $modelPath = Join-Path (Join-Path $ModelsRoot 'Qwen3-8B-GGUF') 'Qwen3-8B-Q4_K_M.gguf'
    $needed = 0
    if (-not (Test-Path -LiteralPath $llamaArchivePath -PathType Leaf)) { $needed += $llama.Llama.Size }
    if (-not (Test-Path -LiteralPath $cudartArchivePath -PathType Leaf)) { $needed += $llama.Cudart.Size }
    if (-not (Test-Path -LiteralPath $modelPath -PathType Leaf)) { $needed += $model.Size }
    $requiredFree = $needed + 1073741824
    if ($drive.AvailableFreeSpace -lt $requiredFree) {
        throw ("Not enough free space on {0}: available {1} bytes, required at least {2} bytes." -f $drive.Name, $drive.AvailableFreeSpace, $requiredFree)
    }

    $llamaDownload = Get-VerifiedDownload -Uri $llama.Llama.Url -FinalPath $llamaArchivePath -ExpectedSize $llama.Llama.Size -ExpectedSha256 $llama.Llama.Sha256 -Label 'llama.cpp CUDA archive' -CurlExe $CurlExe -Offline:$Offline
    $cudartDownload = Get-VerifiedDownload -Uri $llama.Cudart.Url -FinalPath $cudartArchivePath -ExpectedSize $llama.Cudart.Size -ExpectedSha256 $llama.Cudart.Sha256 -Label 'llama.cpp CUDA runtime archive' -CurlExe $CurlExe -Offline:$Offline

    $llamaDir = Join-Path $LlamaRoot ($LlamaTag + '-cuda-' + $CudaFlavor)
    [void](Expand-ZipArchive -ZipPath $llamaDownload.Path -TargetDir $llamaDir -RequiredFiles @('llama-cli.exe'))
    [void](Expand-ZipArchive -ZipPath $cudartDownload.Path -TargetDir $llamaDir)
    $llamaCli = Join-Path $llamaDir 'llama-cli.exe'
    if (-not (Test-Path -LiteralPath $llamaCli -PathType Leaf)) {
        throw "llama-cli.exe is missing after extraction: $llamaCli"
    }
    $cudaBackendDlls = @(Get-ChildItem -LiteralPath $llamaDir -Filter 'ggml-cuda*.dll' -File | Select-Object -ExpandProperty Name | Sort-Object)
    $cudartDlls = @(Get-ChildItem -LiteralPath $llamaDir -Filter 'cudart64_*.dll' -File | Select-Object -ExpandProperty Name | Sort-Object)
    $cublasDlls = @(Get-ChildItem -LiteralPath $llamaDir -Filter 'cublas64_*.dll' -File | Select-Object -ExpandProperty Name | Sort-Object)
    if ($cudaBackendDlls.Count -eq 0) {
        throw "CUDA backend DLLs were not found in $llamaDir"
    }
    if ($cudartDlls.Count -eq 0 -or $cublasDlls.Count -eq 0) {
        throw "CUDA runtime DLLs (cudart64_*/cublas64_*) were not found in $llamaDir"
    }

    $modelDownload = Get-VerifiedDownload -Uri $model.Url -FinalPath $modelPath -ExpectedSize $model.Size -ExpectedSha256 $model.Sha256 -Label 'Qwen3-8B-Q4_K_M.gguf' -CurlExe $CurlExe -Offline:$Offline
    $modelPath = $modelDownload.Path

    Write-Step 'Checking llama-cli CUDA build information...' -Prefix $Prefix
    $versionResult = Invoke-CapturedProcess -FilePath $llamaCli -Arguments @('--version') -WorkingDirectory $llamaDir -TimeoutSeconds 60
    $versionText = ($versionResult.StdOut + "`n" + $versionResult.StdErr).Trim()
    Write-Utf8File (Join-Path $MetaDir ("llama-" + $LlamaTag + '-cuda-' + $CudaFlavor + '.version.txt')) ($versionText + "`n")
    if ($versionResult.ExitCode -ne 0) {
        throw "llama-cli --version exited with code $($versionResult.ExitCode). See $llamaDir"
    }
    Write-Step ("llama-cli --version exit code 0; CUDA backend DLLs: {0}; cudart DLLs: {1}" -f ($cudaBackendDlls -join ', '), ($cudartDlls -join ', ')) -Prefix $Prefix

    if ($PrepareOnly) {
        Write-Step 'PrepareOnly: verified downloads and extraction finished; model was not run.' -Prefix $Prefix
        Write-Output ("LLAMA_CLI=" + $llamaCli)
        Write-Output ("MODEL=" + $modelPath)
        Write-Output ("AI_ROOT=" + $AiRoot)
        Write-Output ("OFFLINE=" + [bool]$Offline)
        return
    }

    $selectorPath = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\selected-framework'
    if (-not (Test-Path -LiteralPath $selectorPath -PathType Leaf)) {
        throw "Python runtime selector from start.cmd was not found: $selectorPath"
    }
    $runtimeDir = ([IO.File]::ReadAllText($selectorPath)).Trim()
    if ([string]::IsNullOrWhiteSpace($runtimeDir)) {
        throw "Python runtime selector is empty: $selectorPath"
    }
    $pythonExe = Join-Path $runtimeDir 'dependencies\python\python.exe'
    if (-not (Test-Path -LiteralPath $pythonExe -PathType Leaf)) {
        throw "Python runtime from start.cmd was not found: $pythonExe"
    }
    $contextScript = Join-Path $PSScriptRoot 'triz_context.py'
    if (-not (Test-Path -LiteralPath $contextScript -PathType Leaf)) {
        throw "Context script was not found: $contextScript"
    }

    $runBase = '8b-' + (Get-Date).ToString('yyyyMMdd-HHmmss')
    $runId = $runBase
    $suffix = 1
    while (Test-Path -LiteralPath (Join-Path $ResultsRoot $runId)) {
        $suffix++
        $runId = $runBase + '-' + $suffix
    }
    $runDir = Ensure-Directory (Join-Path $ResultsRoot $runId)
    $runStartedAt = (Get-Date).ToString('o')

    $gpuInfo = ''
    $nvidiaCommand = Get-Command nvidia-smi.exe -ErrorAction SilentlyContinue
    if ($null -ne $nvidiaCommand) {
        $gpuResult = Invoke-CapturedProcess -FilePath $nvidiaCommand.Source -Arguments @('--query-gpu=name,memory.total,memory.free,driver_version', '--format=csv,noheader') -WorkingDirectory $runDir -TimeoutSeconds 30
        $gpuInfo = ($gpuResult.StdOut + "`n" + $gpuResult.StdErr).Trim()
    }
    Write-Utf8File (Join-Path $runDir 'gpu.txt') ($gpuInfo + "`n")

    $taskText = 'Как определить направление воды в трубе, не вскрывая её?'
    Write-Utf8File (Join-Path $runDir 'task.txt') ($taskText + "`n")

    $instructionText = @'
Ты — консультант по ТРИЗ и инженерной диагностике. Ответь по-русски на вопрос:
«Как определить направление воды в трубе, не вскрывая её?» /no_think

Требования к ответу:
1. «Краткий вывод» — сформулируй ответ или прямо укажи, что данных недостаточно.
2. «Факты и неизвестное» — отдельно перечисли, что дано в условии, и какие данные неизвестны. Не додумывай параметры трубы, расход, давление, температуру, материал трубы и т. п.
3. «Приёмы и эффекты» — для каждой рекомендации укажи точное название, ID записи (R-xxx для правила, ID карточки эффекта, P-xx для приёма из справочника), применимость к условиям задачи, механизм различения направления воды и ограничения. Используй только записи из предоставленных выдержек; не выдумывай названия, ID, механизмы и числовые оценки. Если выдержек нет или подходящей записи в них нет, прямо напиши, что проверенной записи нет, и не подменяй её выдуманной.
4. «Вопросы» — задай уточняющие вопросы, нужные для выбора способа и проверки применимости.
5. «Ограничения и отказ» — перечисли ограничения выбранных записей и прямо откажись от вывода или рекомендации, если данных или подходящих записей недостаточно; укажи, что требуется проверка.

Не выдумывай числовые оценки, проценты, нормативы, результаты измерений и факты о конкретной трубе. Не используй сложную разметку: только простые заголовки и списки.
'@
    Write-Utf8File (Join-Path $runDir 'instruction.txt') ($instructionText + "`n")

    $contextPath = Join-Path $runDir 'context.txt'
    $contextText = ''
    if ($Mode -ne 'Baseline') {
        $contextResult = Invoke-CapturedProcess -FilePath $pythonExe -Arguments @(
            '-X', 'utf8', $contextScript,
            '--query', $taskText,
            '--max-rules', ([string]$MaxRules),
            '--max-effects', ([string]$MaxEffects),
            '--max-principles', ([string]$MaxPrinciples)
        ) -WorkingDirectory $ProjectRoot -TimeoutSeconds 60
        if ($contextResult.ExitCode -ne 0) {
            throw "triz_context.py exited with code $($contextResult.ExitCode): $($contextResult.StdErr)"
        }
        $contextText = $contextResult.StdOut
        if ([string]::IsNullOrWhiteSpace($contextText)) {
            throw 'triz_context.py returned empty context.'
        }
        Write-Utf8File $contextPath $contextText
        $contextMeta = [ordered]@{
            script        = $contextScript
            query         = $taskText
            max_rules     = $MaxRules
            max_effects   = $MaxEffects
            max_principles = $MaxPrinciples
            context_file  = $contextPath
            context_sha256 = Get-Sha256 $contextPath
            context_bytes = (Get-Item -LiteralPath $contextPath).Length
            exit_code     = $contextResult.ExitCode
        }
        Write-Utf8File (Join-Path $runDir 'context_meta.json') ($contextMeta | ConvertTo-Json -Depth 5)
    }
    $instructionHash = $null
    if (Test-Path -LiteralPath (Join-Path $runDir 'instruction.txt')) {
        $instructionHash = Get-Sha256 (Join-Path $runDir 'instruction.txt')
    }

    $baselinePrompt = $instructionText.TrimEnd() + "`n`nЛокальные выдержки: не предоставлены.`n"
    $contextPrompt = $instructionText.TrimEnd() + "`n`nЛокальные выдержки (кандидаты по совпадению слов задачи; совпадение — не подтверждение применимости):`n`n" + $contextText.TrimEnd() + "`n"
    Write-Utf8File (Join-Path $runDir 'prompt_baseline.txt') $baselinePrompt
    if ($Mode -ne 'Baseline') {
        Write-Utf8File (Join-Path $runDir 'prompt_context.txt') $contextPrompt
    }

    function Invoke-LlamaMode {
        param(
            [string]$ModeName,
            [string]$PromptText,
            [int]$StartGpuLayers,
            [string]$ModeRoot,
            [string]$ContextForCheck,
            [bool]$ContextProvided,
            [string]$ModelPath,
            [string]$LlamaCli,
            [string]$LlamaDir,
            [int]$ThreadsCount,
            [int]$ContextWindow,
            [int]$TokensLimit,
            [int]$RandomSeed,
            [int]$AttemptTimeoutSeconds,
            [string]$Python,
            [string]$ContextScriptPath,
            [string]$ProjectDirectory
        )
        $current = [Math]::Max(0, $StartGpuLayers)
        $attempts = New-Object System.Collections.ArrayList
        $attemptNumber = 0
        while ($true) {
            $attemptNumber++
            $attemptDir = Ensure-Directory (Join-Path $ModeRoot ('attempt-' + $attemptNumber + '-ngl-' + $current))
            $promptPath = Join-Path $attemptDir 'prompt.txt'
            $transcriptPath = Join-Path $attemptDir 'transcript.txt'
            Write-Utf8File $promptPath $PromptText

            $llamaArgs = @(
                '-m', $ModelPath,
                '-f', $promptPath,
                '-st',
                '--jinja',
                '-ngl', ([string]$current),
                '-t', ([string]$ThreadsCount),
                '-c', ([string]$ContextWindow),
                '-n', ([string]$TokensLimit),
                '--seed', ([string]$RandomSeed),
                '--temp', '0.3',
                '--top-p', '0.8',
                '--top-k', '20',
                '--min-p', '0',
                '--repeat-penalty', '1.05',
                '--no-warmup',
                '--no-display-prompt',
                '--color', 'off',
                '--simple-io',
                '--perf',
                '-lv', '4',
                '-o', $transcriptPath
            )
            $commandText = (Quote-Arg $LlamaCli) + ' ' + (($llamaArgs | ForEach-Object { Quote-Arg $_ }) -join ' ')
            Write-Utf8File (Join-Path $attemptDir 'command.txt') ($commandText + "`n")
            $startedAt = (Get-Date).ToString('o')
            Write-Step ("[{0}] llama-cli: -ngl {1}, context {2}, max tokens {3}, threads {4}, seed {5}" -f $ModeName, $current, $ContextWindow, $TokensLimit, $ThreadsCount, $RandomSeed) -Prefix $Prefix
            $run = Invoke-CapturedProcess -FilePath $LlamaCli -Arguments $llamaArgs -WorkingDirectory $attemptDir -TimeoutSeconds $AttemptTimeoutSeconds
            Write-Utf8File (Join-Path $attemptDir 'stdout.txt') $run.StdOut
            Write-Utf8File (Join-Path $attemptDir 'stderr.log') $run.StdErr
            $logText = $run.StdOut + "`n" + $run.StdErr
            $oomDetected = Find-OomInLog -ExitCode $run.ExitCode -LogText $logText
            $attemptRecord = [ordered]@{
                attempt      = $attemptNumber
                gpu_layers   = $current
                started_at   = $startedAt
                finished_at  = (Get-Date).ToString('o')
                wall_seconds = $run.ElapsedSeconds
                exit_code    = $run.ExitCode
                oom_detected = $oomDetected
                attempt_dir  = $attemptDir
            }
            [void]$attempts.Add($attemptRecord)
            if ($oomDetected -and $current -gt 0) {
                if ($current -ge 60) { $next = [int]($current / 2) }
                elseif ($current -ge 10) { $next = [int]($current / 2) }
                else { $next = $current - 1 }
                if ($next -ge $current) { $next = $current - 1 }
                if ($next -lt 0) { $next = 0 }
                Write-Step ("[{0}] CUDA OOM at -ngl {1}; retrying with -ngl {2}" -f $ModeName, $current, $next) -Prefix $Prefix
                $current = $next
                continue
            }
            if ($run.ExitCode -ne 0) {
                throw "llama-cli exited with code $($run.ExitCode) in $attemptDir. See stdout.txt and stderr.log."
            }
            if (-not (Test-Path -LiteralPath $transcriptPath -PathType Leaf)) {
                throw "llama-cli did not create transcript: $transcriptPath"
            }
            $transcript = [IO.File]::ReadAllText($transcriptPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
            $assistantMarker = 'Assistant:'
            $assistantIndex = $transcript.LastIndexOf($assistantMarker, [StringComparison]::Ordinal)
            if ($assistantIndex -lt 0) {
                throw "Could not find the Assistant section in transcript: $transcriptPath"
            }
            $answer = $transcript.Substring($assistantIndex + $assistantMarker.Length).Trim()
            if ([string]::IsNullOrWhiteSpace($answer)) {
                throw "llama-cli returned an empty answer. See $attemptDir"
            }
            $answerPath = Join-Path $attemptDir 'answer.md'
            Write-Utf8File $answerPath ($answer + "`n")

            $perfLines = @()
            $cudaLines = @()
            foreach ($line in ($logText -split "`r?`n")) {
                $trimmed = $line.Trim()
                if ($trimmed -match 'print_timing:' -or $trimmed -match 'llama_perf_' -or $trimmed -match 'load_model:' -or $trimmed -match 'init: llama threadpool') {
                    $perfLines += $trimmed
                }
                if ($trimmed -match 'ggml_cuda_init|CUDA[0-9]|offload(ed|ing) .* (layers )?to GPU|load_tensors:.*buffer size|KV buffer size|compute buffer size|CUDA_Host|ggml_backend_cuda|llama_prepare_model_devices|common_memory_breakdown_print') {
                    $cudaLines += $trimmed
                }
            }
            Write-Utf8File (Join-Path $attemptDir 'perf.txt') (($perfLines -join "`n") + "`n")
            Write-Utf8File (Join-Path $attemptDir 'cuda_journal.txt') (($cudaLines -join "`n") + "`n")

            $offloadedLayers = $null
            $totalLayers = $null
            $offloadMatch = [regex]::Match($logText, 'offloaded\s+(\d+)\s*/\s*(\d+)\s+layers to GPU')
            if ($offloadMatch.Success) {
                $offloadedLayers = [int]$offloadMatch.Groups[1].Value
                $totalLayers = [int]$offloadMatch.Groups[2].Value
            }
            $cudaDevices = $null
            $deviceMatches = [regex]::Matches($logText, 'common_param:\s+-\s+CUDA(\d+)\s*:')
            if ($deviceMatches.Count -gt 0) {
                $cudaDevices = $deviceMatches.Count
            }
            $cudaDeviceName = $null
            $deviceNameMatch = [regex]::Match($logText, 'common_param:\s+-\s+CUDA0\s*:\s*([^\r\n]+)')
            if ($deviceNameMatch.Success) {
                $cudaDeviceName = $deviceNameMatch.Groups[1].Value.Trim()
            }
            $usingDevice = $null
            $usingDeviceMatch = [regex]::Match($logText, 'using device (CUDA\d+) \(([^)]+)\)')
            if ($usingDeviceMatch.Success) {
                $usingDevice = $usingDeviceMatch.Groups[1].Value + ' (' + $usingDeviceMatch.Groups[2].Value + ')'
            }
            $cudaModelBufferMib = $null
            $bufferMatch = [regex]::Match($logText, 'CUDA0 model buffer size\s*=\s*([0-9.]+)\s*MiB')
            if ($bufferMatch.Success) {
                $cudaModelBufferMib = [double]$bufferMatch.Groups[1].Value
            }
            $kvSelfMib = $null
            $kvMatch = [regex]::Match($logText, 'CUDA0 KV buffer size\s*=\s*([0-9.]+)\s*MiB')
            if ($kvMatch.Success) {
                $kvSelfMib = [double]$kvMatch.Groups[1].Value
            }
            $cudaComputeBufferMib = $null
            $computeMatch = [regex]::Match($logText, 'CUDA0 compute buffer size\s*=\s*([0-9.]+)\s*MiB')
            if ($computeMatch.Success) {
                $cudaComputeBufferMib = [double]$computeMatch.Groups[1].Value
            }

            $referencesPath = Join-Path $attemptDir 'references.json'
            $checkArgs = @('-X', 'utf8', $ContextScriptPath, '--check-answer', $answerPath)
            if (-not [string]::IsNullOrWhiteSpace($ContextForCheck)) {
                $checkArgs += @('--context', $ContextForCheck)
            }
            $checkResult = Invoke-CapturedProcess -FilePath $Python -Arguments $checkArgs -WorkingDirectory $ProjectDirectory -TimeoutSeconds 60
            if ($checkResult.ExitCode -ne 0) {
                throw "Reference check failed with code $($checkResult.ExitCode): $($checkResult.StdErr)"
            }
            Write-Utf8File $referencesPath $checkResult.StdOut
            $references = $checkResult.StdOut | ConvertFrom-Json
            $referenceRuleIds = @()
            foreach ($ref in @($references.rule_refs)) { $referenceRuleIds += [string]$ref.id }
            $referenceEffectIds = @()
            foreach ($ref in @($references.effect_refs)) { $referenceEffectIds += [string]$ref.id }
            $referencePrincipleIds = @()
            foreach ($ref in @($references.principle_refs)) { $referencePrincipleIds += [string]$ref.id }

            $metrics = [ordered]@{
                mode                   = $ModeName
                attempt_dir            = $attemptDir
                prompt_file            = $promptPath
                transcript_file        = $transcriptPath
                answer_file            = $answerPath
                stdout_file            = (Join-Path $attemptDir 'stdout.txt')
                stderr_file            = (Join-Path $attemptDir 'stderr.log')
                perf_file              = (Join-Path $attemptDir 'perf.txt')
                cuda_journal_file      = (Join-Path $attemptDir 'cuda_journal.txt')
                references_file        = $referencesPath
                started_at             = $startedAt
                finished_at            = (Get-Date).ToString('o')
                wall_seconds           = $run.ElapsedSeconds
                exit_code              = $run.ExitCode
                context_provided       = $ContextProvided
                gpu_layers_requested   = $StartGpuLayers
                gpu_layers_effective   = $current
                retries                = ($attemptNumber - 1)
                attempts               = @($attempts)
                cuda_devices           = $cudaDevices
                cuda_device_name       = $cudaDeviceName
                using_device           = $usingDevice
                offloaded_layers       = $offloadedLayers
                total_layers           = $totalLayers
                cuda_model_buffer_mib  = $cudaModelBufferMib
                kv_self_mib            = $kvSelfMib
                cuda_compute_buffer_mib = $cudaComputeBufferMib
                cuda_journal_lines     = $cudaLines
                perf_lines             = $perfLines
                references_all_valid   = [bool]$references.all_base_ids_valid
                references_in_context  = $references.all_references_in_context
                referenced_rule_ids    = $referenceRuleIds
                referenced_effect_ids  = $referenceEffectIds
                referenced_principle_ids = $referencePrincipleIds
                references_not_in_context = @($references.references_not_in_context)
                unknown_ids            = @($references.unknown_ids)
            }
            return [pscustomobject]@{
                EffectiveGpuLayers = $current
                AttemptDir         = $attemptDir
                AnswerPath         = $answerPath
                Metrics            = $metrics
            }
        }
    }

    $modes = [ordered]@{}
    $effectiveGpuLayers = $GpuLayers
    $baselinePath = ''
    $contextAnswerPath = ''

    if ($Mode -eq 'Both' -or $Mode -eq 'Baseline') {
        $baselineRoot = Ensure-Directory (Join-Path $runDir 'baseline')
        $baselineResult = Invoke-LlamaMode -ModeName 'baseline' -PromptText $baselinePrompt -StartGpuLayers $effectiveGpuLayers -ModeRoot $baselineRoot -ContextForCheck '' -ContextProvided $false -ModelPath $modelPath -LlamaCli $llamaCli -LlamaDir $llamaDir -ThreadsCount $Threads -ContextWindow $ContextSize -TokensLimit $MaxTokens -RandomSeed $Seed -AttemptTimeoutSeconds $TimeoutSeconds -Python $pythonExe -ContextScriptPath $contextScript -ProjectDirectory $ProjectRoot
        $modes['baseline'] = $baselineResult.Metrics
        $effectiveGpuLayers = $baselineResult.EffectiveGpuLayers
        $baselinePath = $baselineResult.AnswerPath
    }
    if ($Mode -eq 'Both' -or $Mode -eq 'Context') {
        $contextRoot = Ensure-Directory (Join-Path $runDir 'context')
        $contextResult = Invoke-LlamaMode -ModeName 'context' -PromptText $contextPrompt -StartGpuLayers $effectiveGpuLayers -ModeRoot $contextRoot -ContextForCheck $contextPath -ContextProvided $true -ModelPath $modelPath -LlamaCli $llamaCli -LlamaDir $llamaDir -ThreadsCount $Threads -ContextWindow $ContextSize -TokensLimit $MaxTokens -RandomSeed $Seed -AttemptTimeoutSeconds $TimeoutSeconds -Python $pythonExe -ContextScriptPath $contextScript -ProjectDirectory $ProjectRoot
        $modes['context'] = $contextResult.Metrics
        $effectiveGpuLayers = $contextResult.EffectiveGpuLayers
        $contextAnswerPath = $contextResult.AnswerPath
    }

    $cudaCacheFiles = @()
    if (Test-Path -LiteralPath $CudaCacheDir) {
        $cudaCacheFiles = @(Get-ChildItem -LiteralPath $CudaCacheDir -Recurse -File -Force -ErrorAction SilentlyContinue | Select-Object -ExpandProperty FullName)
    }
    $cudaDiskCacheDisabled = ($env:CUDA_CACHE_DISABLE -eq '1') -and ($cudaCacheFiles.Count -eq 0)

    $metrics = [ordered]@{
        run_id               = $runId
        started_at           = $runStartedAt
        finished_at          = (Get-Date).ToString('o')
        mode                 = $Mode
        offline              = [bool]$Offline
        max_tokens           = $MaxTokens
        context_size         = $ContextSize
        threads              = $Threads
        seed                 = $Seed
        temperature          = 0.3
        task_file            = (Join-Path $runDir 'task.txt')
        instruction_file     = (Join-Path $runDir 'instruction.txt')
        instruction_sha256   = $instructionHash
        context_file         = if ($Mode -ne 'Baseline') { $contextPath } else { $null }
        prompt_baseline_file = (Join-Path $runDir 'prompt_baseline.txt')
        prompt_context_file  = if ($Mode -ne 'Baseline') { (Join-Path $runDir 'prompt_context.txt') } else { $null }
        llama_tag            = $LlamaTag
        cuda_flavor          = $CudaFlavor
        llama_archive        = $llama.Llama.Name
        llama_archive_sha256 = $llama.Llama.Sha256
        cudart_archive       = $llama.Cudart.Name
        cudart_archive_sha256 = $llama.Cudart.Sha256
        model_repo           = $model.RepoId
        model_revision       = $model.Revision
        model_commit         = $model.ResolvedCommit
        model_file           = $model.FileName
        model_sha256         = $model.Sha256
        model_path           = $modelPath
        llama_cli            = $llamaCli
        llama_dir            = $llamaDir
        llama_version        = $versionText
        cuda_backend_dlls    = $cudaBackendDlls
        cudart_dlls          = $cudartDlls
        cublas_dlls          = $cublasDlls
        gpu_info             = $gpuInfo
        python_exe           = $pythonExe
        cuda_cache_disable_env = $env:CUDA_CACHE_DISABLE
        cuda_cache_path_env  = $env:CUDA_CACHE_PATH
        cuda_cache_files     = $cudaCacheFiles
        cuda_disk_cache_disabled = $cudaDiskCacheDisabled
        modes                = $modes
    }
    Write-Utf8File (Join-Path $runDir 'metrics.json') ($metrics | ConvertTo-Json -Depth 12)

    Write-Step ("Done in {0} s. Result directory: {1}" -f ((Get-Date) - [datetime]$runStartedAt).TotalSeconds, $runDir) -Prefix $Prefix
    if ($baselinePath) { Write-Output ("BASELINE_ANSWER=" + $baselinePath) }
    if ($contextAnswerPath) { Write-Output ("CONTEXT_ANSWER=" + $contextAnswerPath) }
    Write-Output ("RESULT_DIR=" + $runDir)
} catch {
    $exitCode = 1
    Write-Error ("[" + $Prefix + "] ERROR: " + $_.Exception.Message)
} finally {
    foreach ($name in $envNamesToRestore) {
        [Environment]::SetEnvironmentVariable($name, $savedEnv[$name], [EnvironmentVariableTarget]::Process)
    }
}
if ($exitCode -ne 0) { exit $exitCode }
