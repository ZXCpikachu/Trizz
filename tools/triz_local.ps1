#requires -Version 5.1
<#
.SYNOPSIS
    Отдельный локальный экспериментальный пилот с llama.cpp и Qwen3-4B-GGUF.

.DESCRIPTION
    Скачивает официальные сборки llama.cpp (Windows x64 CPU) с GitHub и модель
    Qwen/Qwen3-4B-GGUF Q4_K_M с Hugging Face, проверяет SHA-256 по метаданным и
    запускает llama-cli в одноразовом режиме. Все файлы, кэши и временные
    каталоги находятся только внутри F:\triz\.local-ai. Приложение TRIZ DSS,
    системные настройки и серверы не используются.

    Скрипт не перезаписывает существующие файлы: совпадающие по размеру и
    SHA-256 файлы переиспользуются, несовпадающие вызывают ошибку.
#>
[CmdletBinding()]
param(
    [string]$LlamaTag = 'b13580',
    [string]$ModelRevision = 'bc640142c66e1fdd12af0bd68f40445458f3869b',
    [int]$MaxTokens = 1400,
    [int]$ContextSize = 4096,
    [int]$Threads = 0,
    [int]$Seed = 42,
    [int]$TimeoutSeconds = 900,
    [switch]$PrepareOnly
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

. (Join-Path $PSScriptRoot 'triz_common.ps1')

function Resolve-LlamaRelease {
    param([string]$Tag)
    $releaseText = $null
    $release = $null
    $asset = $null

    if ($Tag -eq 'latest') {
        $releasesText = Get-JsonText 'https://api.github.com/repos/ggml-org/llama.cpp/releases?per_page=30'
        $releases = $releasesText | ConvertFrom-Json
        foreach ($candidateRelease in @($releases)) {
            if ([bool](Get-Prop $candidateRelease 'draft' $false)) { continue }
            $candidateAsset = @($candidateRelease.assets) | Where-Object { $_.name -match '^llama-b\d+-bin-win-cpu-x64\.zip$' } | Select-Object -First 1
            if ($null -ne $candidateAsset) {
                $release = $candidateRelease
                $asset = $candidateAsset
                break
            }
        }
        if ($null -eq $asset) {
            throw 'No llama.cpp release with asset matching llama-b*-bin-win-cpu-x64.zip was found.'
        }
        $releaseText = $release | ConvertTo-Json -Depth 10
    } else {
        if ($Tag -notmatch '^b\d+$') {
            throw "Unsupported -LlamaTag '$Tag': expected b<digits> or latest."
        }
        $releaseText = Get-JsonText ("https://api.github.com/repos/ggml-org/llama.cpp/releases/tags/" + $Tag)
        $release = $releaseText | ConvertFrom-Json
        $expectedName = "llama-$Tag-bin-win-cpu-x64.zip"
        $asset = @($release.assets) | Where-Object { $_.name -eq $expectedName } | Select-Object -First 1
        if ($null -eq $asset) {
            throw "Release $Tag does not contain asset $expectedName."
        }
    }

    $resolvedTag = [string](Get-Prop $release 'tag_name' '')
    if ($resolvedTag -notmatch '^b\d+$') {
        throw "Unexpected llama.cpp release tag: '$resolvedTag'."
    }
    $assetName = [string](Get-Prop $asset 'name' '')
    if ($assetName -ne "llama-$resolvedTag-bin-win-cpu-x64.zip") {
        throw "Unexpected asset name '$assetName' for release $resolvedTag."
    }
    $digest = [string](Get-Prop $asset 'digest' '')
    if ($digest -notmatch '^sha256:([0-9a-fA-F]{64})$') {
        throw "GitHub metadata has no sha256 digest for $assetName; refusing an unverified download."
    }
    $assetSha = $Matches[1].ToLowerInvariant()
    $size = [long](Get-Prop $asset 'size' 0)
    if ($size -le 0) { throw "Invalid size for $assetName." }
    $url = [string](Get-Prop $asset 'browser_download_url' '')
    $expectedUrl = "https://github.com/ggml-org/llama.cpp/releases/download/$resolvedTag/$assetName"
    if ($url -ne $expectedUrl) {
        throw "Unexpected download URL for $assetName`: $url"
    }

    return [pscustomobject]@{
        Tag             = $resolvedTag
        Name            = $assetName
        Size            = $size
        Sha256          = $assetSha
        Url             = $url
        PublishedAt     = [string](Get-Prop $release 'published_at' '')
        TargetCommitish = [string](Get-Prop $release 'target_commitish' '')
        ReleaseText     = $releaseText
    }
}

$savedEnv = @{}
foreach ($name in $envNames) {
    $savedEnv[$name] = [Environment]::GetEnvironmentVariable($name, [EnvironmentVariableTarget]::Process)
}

$exitCode = 0
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    foreach ($dir in @($AiRoot, $TmpDir, $HomeDir, $CacheDir, $ConfigDir, $DataDir, $DownloadsDir, $LlamaRoot, $ModelsRoot, $MetaDir, $ResultsRoot,
            (Join-Path $CacheDir 'huggingface'), (Join-Path $CacheDir 'llama'), (Join-Path $CacheDir 'pip'), (Join-Path $CacheDir 'torch'), (Join-Path $CacheDir 'xdg'))) {
        Ensure-Directory $dir | Out-Null
    }

    $processEnv = @{
        TEMP                 = $TmpDir
        TMP                  = $TmpDir
        TMPDIR               = $TmpDir
        HOME                 = $HomeDir
        CURL_HOME            = $HomeDir
        XDG_CACHE_HOME       = (Join-Path $CacheDir 'xdg')
        XDG_CONFIG_HOME      = $ConfigDir
        XDG_DATA_HOME        = $DataDir
        HF_HOME              = (Join-Path $CacheDir 'huggingface')
        HF_HUB_CACHE         = (Join-Path $CacheDir 'huggingface\hub')
        HUGGINGFACE_HUB_CACHE = (Join-Path $CacheDir 'huggingface\hub')
        TRANSFORMERS_CACHE   = (Join-Path $CacheDir 'huggingface\hub')
        HF_HUB_DISABLE_TELEMETRY = '1'
        DO_NOT_TRACK         = '1'
        LLAMA_CACHE          = (Join-Path $CacheDir 'llama')
        PIP_CACHE_DIR        = (Join-Path $CacheDir 'pip')
        TORCH_HOME           = (Join-Path $CacheDir 'torch')
        NO_COLOR             = '1'
    }
    foreach ($key in $processEnv.Keys) {
        [Environment]::SetEnvironmentVariable($key, $processEnv[$key], [EnvironmentVariableTarget]::Process)
    }

    $curlCommand = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($null -eq $curlCommand) {
        throw 'curl.exe was not found in PATH. Windows 10/11 curl.exe is required for downloads.'
    }
    $CurlExe = $curlCommand.Source
    if (-not (Test-Path -LiteralPath $CurlExe -PathType Leaf)) {
        throw "curl.exe path not found: $CurlExe"
    }

    if ($Threads -le 0) {
        $Threads = [Math]::Max(1, [Math]::Min(8, [Environment]::ProcessorCount))
    }

    Write-Step "Project root: $ProjectRoot"
    Write-Step "Local AI root: $AiRoot"

    Write-Step 'Checking llama.cpp release metadata on GitHub...'
    $llama = Resolve-LlamaRelease -Tag $LlamaTag
    Write-Step ("llama.cpp {0}: {1} bytes, sha256 {2}" -f $llama.Tag, $llama.Size, $llama.Sha256)
    $llamaMetaPath = Join-Path $MetaDir ("llama-" + $llama.Tag + '.release.json')
    Write-Utf8File $llamaMetaPath $llama.ReleaseText

    Write-Step 'Checking Qwen/Qwen3-4B-GGUF metadata on Hugging Face...'
    $model = Resolve-HfModel -Revision $ModelRevision
    Write-Step ("Model {0}@{1}: {2} bytes, sha256 {3}" -f $model.RepoId, $model.Revision, $model.Size, $model.Sha256)
    Write-Utf8File (Join-Path $MetaDir 'qwen3-4b-gguf.model.json') $model.InfoText
    Write-Utf8File (Join-Path $MetaDir 'qwen3-4b-gguf.tree.json') $model.TreeText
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
    Write-Utf8File (Join-Path $MetaDir 'qwen3-4b-q4_k_m.meta.json') ($modelMeta | ConvertTo-Json -Depth 5)

    $drive = New-Object System.IO.DriveInfo -ArgumentList ([IO.Path]::GetPathRoot($AiRoot))
    $llamaArchivePath = Join-Path $DownloadsDir $llama.Name
    $llamaNeeded = 0
    if (-not (Test-Path -LiteralPath $llamaArchivePath -PathType Leaf)) { $llamaNeeded = $llama.Size }
    $modelPath = Join-Path (Join-Path $ModelsRoot 'Qwen3-4B-GGUF') 'Qwen3-4B-Q4_K_M.gguf'
    $modelNeeded = 0
    if (-not (Test-Path -LiteralPath $modelPath -PathType Leaf)) { $modelNeeded = $model.Size }
    $requiredFree = $llamaNeeded + $modelNeeded + 536870912
    if ($drive.AvailableFreeSpace -lt $requiredFree) {
        throw ("Not enough free space on {0}: available {1} bytes, required at least {2} bytes." -f $drive.Name, $drive.AvailableFreeSpace, $requiredFree)
    }

    $llamaDownload = Get-VerifiedDownload -Uri $llama.Url -FinalPath $llamaArchivePath -ExpectedSize $llama.Size -ExpectedSha256 $llama.Sha256 -Label 'llama.cpp archive' -CurlExe $CurlExe
    $llamaDir = Join-Path $LlamaRoot $llama.Tag
    $llamaCli = Expand-LlamaArchive -ZipPath $llamaDownload.Path -TargetDir $llamaDir

    $modelDownload = Get-VerifiedDownload -Uri $model.Url -FinalPath $modelPath -ExpectedSize $model.Size -ExpectedSha256 $model.Sha256 -Label 'Qwen3-4B-Q4_K_M.gguf' -CurlExe $CurlExe
    $modelPath = $modelDownload.Path

    Write-Step 'Checking llama-cli build information...'
    $versionResult = Invoke-CapturedProcess -FilePath $llamaCli -Arguments @('--version') -WorkingDirectory $llamaDir -TimeoutSeconds 60
    $versionText = ($versionResult.StdOut + "`n" + $versionResult.StdErr).Trim()
    Write-Utf8File (Join-Path $MetaDir ("llama-" + $llama.Tag + '.version.txt')) ($versionText + "`n")
    $cpuBackends = @(Get-ChildItem -LiteralPath $llamaDir -Filter 'ggml-cpu-*.dll' -File | Select-Object -ExpandProperty Name | Sort-Object)
    $avx2BackendPresent = ($cpuBackends -contains 'ggml-cpu-haswell.dll') -and ($cpuBackends -contains 'ggml-cpu-skylakex.dll')
    Write-Step ("llama-cli --version exit code {0}; AVX2-capable CPU backend DLLs present: {1} ({2} backends)" -f $versionResult.ExitCode, $avx2BackendPresent, $cpuBackends.Count)

    if ($PrepareOnly) {
        Write-Step 'PrepareOnly: downloads and extraction finished; llama-cli was not run.'
        Write-Output ("LLAMA_CLI=" + $llamaCli)
        Write-Output ("MODEL=" + $modelPath)
        Write-Output ("AI_ROOT=" + $AiRoot)
        return
    }

    $runBase = (Get-Date).ToString('yyyyMMdd-HHmmss')
    $runId = $runBase
    $suffix = 1
    while (Test-Path -LiteralPath (Join-Path $ResultsRoot $runId)) {
        $suffix++
        $runId = $runBase + '-' + $suffix
    }
    $runDir = Ensure-Directory (Join-Path $ResultsRoot $runId)
    $promptPath = Join-Path $runDir 'prompt.txt'
    $transcriptPath = Join-Path $runDir 'transcript.txt'

    $promptText = @'
Ты — консультант по ТРИЗ и инженерной диагностике. Ответь по-русски на вопрос:
«Как определить направление воды в трубе, не вскрывая её?» /no_think

Требования к ответу:
1. «Область» — определи предметную область задачи и кратко обоснуй.
2. «Факты и неизвестное» — отдельно перечисли, что дано в условии, и какие данные неизвестны. Не додумывай параметры трубы, расход, давление, материал и т. п.
3. «Обоснование выбора ТРИЗ» — сформулируй ключевое противоречие или проблему и выбери 1–3 приёма или подхода ТРИЗ; объясни, почему они подходят.
4. «Применение» — покажи, как применить выбранные приёмы к определению направления воды в трубе без вскрытия; дай несколько вариантов с физическим принципом работы.
5. «Вопросы» — задай уточняющие вопросы, которые нужны для выбора способа.
6. «Гипотезы и проверка» — перечисли проверяемые гипотезы и для каждой укажи способ проверки или измерения.

Не выдумывай числовые оценки, проценты, нормативы, результаты измерений и факты о конкретной трубе. Если данных нет, прямо пиши «неизвестно» или «требует проверки». Не используй сложную разметку: только простые заголовки и списки.
'@
    Write-Utf8File $promptPath ($promptText + "`n")

    $llamaArgs = @(
        '-m', $modelPath,
        '-f', $promptPath,
        '-st',
        '--jinja',
        '-ngl', '0',
        '-t', ([string]$Threads),
        '-c', ([string]$ContextSize),
        '-n', ([string]$MaxTokens),
        '--seed', ([string]$Seed),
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
        '-lv', '3',
        '-o', $transcriptPath
    )
    $commandText = (Quote-Arg $llamaCli) + ' ' + (($llamaArgs | ForEach-Object { Quote-Arg $_ }) -join ' ')
    Write-Utf8File (Join-Path $runDir 'command.txt') ($commandText + "`n")

    $runStartedAt = (Get-Date).ToString('o')
    Write-Step ("Running llama-cli (max tokens {0}, context {1}, threads {2}, seed {3})..." -f $MaxTokens, $ContextSize, $Threads, $Seed)
    $runResult = Invoke-CapturedProcess -FilePath $llamaCli -Arguments $llamaArgs -WorkingDirectory $runDir -TimeoutSeconds $TimeoutSeconds
    Write-Utf8File (Join-Path $runDir 'stdout.txt') $runResult.StdOut
    Write-Utf8File (Join-Path $runDir 'stderr.log') $runResult.StdErr

    if (-not (Test-Path -LiteralPath $transcriptPath -PathType Leaf)) {
        throw "llama-cli did not create the output transcript: $transcriptPath"
    }
    $transcript = [IO.File]::ReadAllText($transcriptPath, (New-Object System.Text.UTF8Encoding -ArgumentList $false))
    $assistantMarker = 'Assistant:'
    $assistantIndex = $transcript.LastIndexOf($assistantMarker, [StringComparison]::Ordinal)
    if ($assistantIndex -lt 0) {
        throw "Could not find the Assistant section in transcript: $transcriptPath"
    }
    $answer = $transcript.Substring($assistantIndex + $assistantMarker.Length).Trim()
    if ([string]::IsNullOrWhiteSpace($answer)) {
        throw "llama-cli returned an empty answer. See $runDir"
    }
    Write-Utf8File (Join-Path $runDir 'answer.md') ($answer + "`n")

    $perfLines = @()
    foreach ($line in ($runResult.StdErr -split "`r?`n")) {
        if ($line -match 'print_timing:' -or $line -match 'llama_perf_' -or $line -match 'load_model:' -or $line -match 'init: llama threadpool') {
            $perfLines += $line.Trim()
        }
    }
    Write-Utf8File (Join-Path $runDir 'perf.txt') (($perfLines -join "`n") + "`n")

    $metrics = [ordered]@{
        run_id            = $runId
        started_at        = $runStartedAt
        finished_at       = (Get-Date).ToString('o')
        wall_seconds      = $runResult.ElapsedSeconds
        exit_code         = $runResult.ExitCode
        max_tokens        = $MaxTokens
        context_size      = $ContextSize
        threads           = $Threads
        seed              = $Seed
        temperature       = 0.3
        prompt_file       = $promptPath
        transcript_file   = $transcriptPath
        answer_file       = (Join-Path $runDir 'answer.md')
        stdout_file       = (Join-Path $runDir 'stdout.txt')
        stderr_file       = (Join-Path $runDir 'stderr.log')
        perf_file         = (Join-Path $runDir 'perf.txt')
        llama_tag         = $llama.Tag
        llama_asset       = $llama.Name
        llama_sha256      = $llama.Sha256
        llama_url         = $llama.Url
        model_repo        = $model.RepoId
        model_revision    = $model.Revision
        model_commit      = $model.ResolvedCommit
        model_file        = $model.FileName
        model_sha256      = $model.Sha256
        model_url         = $model.Url
        llama_cli         = $llamaCli
        model_path        = $modelPath
        llama_version     = $versionText
        cpu_backend_dlls  = $cpuBackends
        avx2_backend_present = $avx2BackendPresent
        perf_lines        = $perfLines
    }
    Write-Utf8File (Join-Path $runDir 'metrics.json') ($metrics | ConvertTo-Json -Depth 8)

    if ($runResult.ExitCode -ne 0) {
        throw "llama-cli exited with code $($runResult.ExitCode). See $runDir"
    }

    Write-Step ("Done in {0} s. Result directory: {1}" -f $runResult.ElapsedSeconds, $runDir)
    Write-Output ("ANSWER_FILE=" + (Join-Path $runDir 'answer.md'))
    Write-Output ("RESULT_DIR=" + $runDir)
    Write-Output '----- ANSWER -----'
    Write-Output $answer
} catch {
    $exitCode = 1
    Write-Error ("[triz-local] ERROR: " + $_.Exception.Message)
} finally {
    foreach ($name in $envNames) {
        [Environment]::SetEnvironmentVariable($name, $savedEnv[$name], [EnvironmentVariableTarget]::Process)
    }
}
if ($exitCode -ne 0) { exit $exitCode }
