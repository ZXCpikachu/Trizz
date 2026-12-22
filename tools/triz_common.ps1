#requires -Version 5.1
<#
.SYNOPSIS
    Общие функции локальных экспериментальных пилотов TRIZ DSS (вне приложения).

.DESCRIPTION
    Подключается через dot-source из tools/triz_local.ps1 (Qwen3-4B, CPU) и
    tools/triz_8b.ps1 (Qwen3-8B, CUDA). Все пути, временные файлы, кэши и
    результаты находятся только внутри F:\triz\.local-ai. Общие функции
    проверяют загрузки по размеру и SHA-256, безопасно распаковывают архивы и
    запускают дочерние процессы с перехватом вывода.
#>

Set-StrictMode -Version Latest

$ProjectRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if (-not (Test-Path -LiteralPath $ProjectRoot -PathType Container)) {
    throw "Project root not found: $ProjectRoot"
}
$AiRoot = [IO.Path]::GetFullPath((Join-Path $ProjectRoot '.local-ai'))
$AiPrefix = $AiRoot.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
if (-not $AiRoot.StartsWith($ProjectRoot.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to use .local-ai outside project root: $AiRoot"
}

$TmpDir = Join-Path $AiRoot 'tmp'
$HomeDir = Join-Path $AiRoot 'home'
$CacheDir = Join-Path $AiRoot 'cache'
$ConfigDir = Join-Path $AiRoot 'config'
$DataDir = Join-Path $AiRoot 'data'
$DownloadsDir = Join-Path $AiRoot 'downloads'
$LlamaRoot = Join-Path $AiRoot 'llama.cpp'
$ModelsRoot = Join-Path $AiRoot 'models'
$MetaDir = Join-Path $AiRoot 'meta'
$ResultsRoot = Join-Path $AiRoot 'results'
$CudaCacheDir = Join-Path $CacheDir 'cuda'

function Write-Step {
    param([string]$Message, [string]$Prefix = 'triz-local')
    Write-Host ("[" + $Prefix + "] " + $Message)
}

function Assert-InsideAiRoot {
    param([string]$Path)
    $full = [IO.Path]::GetFullPath($Path)
    if ($full -ne $AiRoot -and -not $full.StartsWith($AiPrefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Path escapes .local-ai: $full"
    }
    return $full
}

function Ensure-Directory {
    param([string]$Path)
    $full = Assert-InsideAiRoot $Path
    if (-not (Test-Path -LiteralPath $full -PathType Container)) {
        [void](New-Item -ItemType Directory -Path $full -Force)
    }
    return $full
}

function Write-Utf8File {
    param([string]$Path, [string]$Text)
    $full = Assert-InsideAiRoot $Path
    $parent = [IO.Path]::GetDirectoryName($full)
    if ($parent) { Ensure-Directory $parent | Out-Null }
    $encoding = New-Object System.Text.UTF8Encoding -ArgumentList $false
    [IO.File]::WriteAllText($full, $Text, $encoding)
}

function Get-Prop {
    param($Object, [string]$Name, $Default = $null)
    if ($null -eq $Object) { return $Default }
    $prop = $Object.PSObject.Properties[$Name]
    if ($null -eq $prop) { return $Default }
    return $prop.Value
}

function Get-Sha256 {
    param([string]$Path)
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Get-JsonText {
    param([string]$Uri)
    $headers = @{ 'User-Agent' = 'triz-local-pilot/1.0' }
    $response = Invoke-WebRequest -Uri $Uri -Headers $headers -UseBasicParsing -TimeoutSec 60
    if ($response.StatusCode -ne 200) {
        throw "HTTP $($response.StatusCode) for $Uri"
    }
    return [string]$response.Content
}

function Resolve-HfModel {
    param(
        [string]$Revision,
        [string]$RepoId = 'Qwen/Qwen3-4B-GGUF',
        [string]$FileName = 'Qwen3-4B-Q4_K_M.gguf'
    )
    if ([string]::IsNullOrWhiteSpace($Revision) -or $Revision -notmatch '^[A-Za-z0-9._/-]+$') {
        throw "Unsupported -ModelRevision '$Revision'."
    }
    if ($RepoId -notmatch '^[A-Za-z0-9._/-]+$' -or $FileName -notmatch '^[A-Za-z0-9._-]+\.gguf$') {
        throw "Unsupported Hugging Face model reference: $RepoId/$FileName."
    }
    $apiBase = 'https://huggingface.co/api/models/' + $RepoId
    $infoText = Get-JsonText $apiBase
    $info = $infoText | ConvertFrom-Json
    $resolvedRepoId = [string](Get-Prop $info 'id' '')
    if ($resolvedRepoId -ne $RepoId) {
        throw "Unexpected Hugging Face model id: '$resolvedRepoId'."
    }
    $resolvedCommit = [string](Get-Prop $info 'sha' '')
    if ($Revision -eq 'main') {
        if ($resolvedCommit -notmatch '^[0-9a-fA-F]{40}$') {
            throw 'Hugging Face metadata has no commit sha for main.'
        }
    }

    $treeUri = $apiBase + '/tree/' + $Revision
    $treeText = Get-JsonText $treeUri
    $tree = $treeText | ConvertFrom-Json
    $entry = @($tree) | Where-Object { ([string](Get-Prop $_ 'path' '')) -eq $FileName } | Select-Object -First 1
    if ($null -eq $entry) {
        throw "File $FileName not found in $RepoId at revision $Revision."
    }
    $lfs = Get-Prop $entry 'lfs'
    if ($null -eq $lfs) {
        throw "Hugging Face metadata has no LFS SHA-256 for $FileName."
    }
    $sha = [string](Get-Prop $lfs 'oid' '')
    if ($sha -notmatch '^[0-9a-fA-F]{64}$') {
        throw "Hugging Face metadata has no valid LFS SHA-256 for $FileName."
    }
    $sha = $sha.ToLowerInvariant()
    $size = [long](Get-Prop $entry 'size' 0)
    $lfsSize = [long](Get-Prop $lfs 'size' 0)
    if ($size -le 0 -or $lfsSize -ne $size) {
        throw "Invalid size metadata for $FileName`: entry=$size lfs=$lfsSize."
    }
    $url = "https://huggingface.co/$RepoId/resolve/$Revision/$FileName"

    return [pscustomobject]@{
        RepoId          = $RepoId
        FileName        = $FileName
        Revision        = $Revision
        ResolvedCommit  = $resolvedCommit
        Size            = $size
        Sha256          = $sha
        Url             = $url
        License         = [string](Get-Prop (Get-Prop $info 'cardData') 'license' '')
        InfoText        = $infoText
        TreeText        = $treeText
    }
}

function Get-VerifiedDownload {
    param(
        [string]$Uri,
        [string]$FinalPath,
        [long]$ExpectedSize,
        [string]$ExpectedSha256,
        [string]$Label,
        [string]$CurlExe,
        [switch]$Offline
    )
    $final = Assert-InsideAiRoot $FinalPath
    $expectedSha = $ExpectedSha256.ToLowerInvariant()
    $finalDir = [IO.Path]::GetDirectoryName($final)

    if (Test-Path -LiteralPath $final -PathType Leaf) {
        $existingSize = (Get-Item -LiteralPath $final).Length
        if ($existingSize -ne $ExpectedSize) {
            throw "Existing $Label has size $existingSize, expected $ExpectedSize. Refusing to overwrite: $final"
        }
        $existingSha = Get-Sha256 $final
        if ($existingSha -ne $expectedSha) {
            throw "Existing $Label has SHA-256 $existingSha, expected $expectedSha. Refusing to overwrite: $final"
        }
        Write-Step "$Label already present and verified: $final"
        return [pscustomobject]@{ Path = $final; Downloaded = $false; Sha256 = $existingSha; Size = $existingSize; ElapsedSeconds = 0 }
    }

    if ($Offline) {
        throw "Offline mode: required verified file is missing: $final"
    }
    if ([string]::IsNullOrWhiteSpace($CurlExe)) {
        throw "curl.exe is required to download $Label."
    }

    Ensure-Directory $finalDir | Out-Null
    Ensure-Directory $TmpDir | Out-Null
    $part = Assert-InsideAiRoot (Join-Path $TmpDir ((Split-Path -Leaf $final) + '.part'))

    if (Test-Path -LiteralPath $part -PathType Leaf) {
        $partSize = (Get-Item -LiteralPath $part).Length
        if ($partSize -gt $ExpectedSize) {
            Remove-Item -LiteralPath $part -Force
        } elseif ($partSize -eq $ExpectedSize) {
            $partSha = Get-Sha256 $part
            if ($partSha -eq $expectedSha) {
                if (Test-Path -LiteralPath $final) {
                    throw "Refusing to overwrite file that appeared during download: $final"
                }
                Move-Item -LiteralPath $part -Destination $final
                return [pscustomobject]@{ Path = $final; Downloaded = $true; Sha256 = $partSha; Size = $partSize; ElapsedSeconds = 0 }
            }
            Remove-Item -LiteralPath $part -Force
        }
    }

    Write-Step ("Downloading {0} ({1} bytes) from {2}" -f $Label, $ExpectedSize, $Uri)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $curlArgs = @(
        '--fail', '--location', '--silent', '--show-error',
        '--retry', '5', '--retry-delay', '5', '--connect-timeout', '30',
        '--continue-at', '-', '--output', $part, $Uri
    )
    & $CurlExe @curlArgs
    $curlExit = $LASTEXITCODE
    $watch.Stop()
    if ($curlExit -ne 0) {
        throw "curl.exe failed with exit code $curlExit while downloading $Label; partial file kept for resume: $part"
    }
    if (-not (Test-Path -LiteralPath $part -PathType Leaf)) {
        throw "Downloaded file is missing: $part"
    }
    $actualSize = (Get-Item -LiteralPath $part).Length
    if ($actualSize -ne $ExpectedSize) {
        throw "Size mismatch for $Label`: got $actualSize, expected $ExpectedSize ($part)"
    }
    $actualSha = Get-Sha256 $part
    if ($actualSha -ne $expectedSha) {
        Remove-Item -LiteralPath $part -Force -ErrorAction SilentlyContinue
        throw "SHA-256 mismatch for $Label`: got $actualSha, expected $expectedSha"
    }
    if (Test-Path -LiteralPath $final) {
        $existingSize = (Get-Item -LiteralPath $final).Length
        $existingSha = Get-Sha256 $final
        if ($existingSize -ne $ExpectedSize -or $existingSha -ne $expectedSha) {
            throw "Refusing to overwrite non-matching file that appeared during download: $final"
        }
        Remove-Item -LiteralPath $part -Force
    } else {
        Move-Item -LiteralPath $part -Destination $final
    }
    $elapsed = [math]::Round($watch.Elapsed.TotalSeconds, 2)
    Write-Step ("{0} downloaded and verified in {1} s" -f $Label, $elapsed)
    return [pscustomobject]@{ Path = $final; Downloaded = $true; Sha256 = $actualSha; Size = $actualSize; ElapsedSeconds = $elapsed }
}

function Expand-ZipArchive {
    param(
        [string]$ZipPath,
        [string]$TargetDir,
        [string[]]$RequiredFiles = @()
    )
    $target = Assert-InsideAiRoot $TargetDir

    $allPresent = (@($RequiredFiles).Count -gt 0)
    foreach ($required in @($RequiredFiles)) {
        if (-not (Test-Path -LiteralPath (Join-Path $target $required) -PathType Leaf)) {
            $allPresent = $false
            break
        }
    }
    if ($allPresent -and (Test-Path -LiteralPath $target -PathType Container)) {
        Write-Step "Archive contents already extracted: $target"
        return $target
    }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    Ensure-Directory $TmpDir | Out-Null
    $extractRoot = Assert-InsideAiRoot (Join-Path $TmpDir ('extract-' + [Guid]::NewGuid().ToString('N')))
    try {
        $zip = [IO.Compression.ZipFile]::OpenRead($ZipPath)
        try {
            $extractPrefix = $extractRoot.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
            foreach ($entry in $zip.Entries) {
                $name = $entry.FullName.Replace('\', '/')
                if ([string]::IsNullOrEmpty($name)) { continue }
                if ($name.StartsWith('/') -or $name -match '(^|/)\.\.(/|$)' -or $name -match '^[A-Za-z]:') {
                    throw "Unsafe zip entry: $($entry.FullName)"
                }
                $dest = [IO.Path]::GetFullPath((Join-Path $extractRoot $name))
                if (-not $dest.StartsWith($extractPrefix, [StringComparison]::OrdinalIgnoreCase)) {
                    throw "Unsafe zip entry target: $($entry.FullName)"
                }
            }
        } finally {
            $zip.Dispose()
        }

        [IO.Compression.ZipFile]::ExtractToDirectory($ZipPath, $extractRoot)
        Ensure-Directory $target | Out-Null
        $targetPrefix = $target.TrimEnd([IO.Path]::DirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
        $files = @(Get-ChildItem -LiteralPath $extractRoot -File -Recurse)
        foreach ($file in $files) {
            $relative = $file.FullName.Substring($extractRoot.TrimEnd([IO.Path]::DirectorySeparatorChar).Length).TrimStart([IO.Path]::DirectorySeparatorChar)
            $destPath = [IO.Path]::GetFullPath((Join-Path $target $relative))
            if (-not $destPath.StartsWith($targetPrefix, [StringComparison]::OrdinalIgnoreCase)) {
                throw "Unsafe extracted file target: $relative"
            }
            $destDir = [IO.Path]::GetDirectoryName($destPath)
            if ($destDir) { Ensure-Directory $destDir | Out-Null }
            if (Test-Path -LiteralPath $destPath -PathType Leaf) {
                $existingSha = Get-Sha256 $destPath
                $newSha = Get-Sha256 $file.FullName
                if ($existingSha -ne $newSha) {
                    throw "Refusing to overwrite different existing file during extraction: $destPath"
                }
                continue
            }
            Move-Item -LiteralPath $file.FullName -Destination $destPath
        }
        foreach ($required in $RequiredFiles) {
            if (-not (Test-Path -LiteralPath (Join-Path $target $required) -PathType Leaf)) {
                throw "Required file $required was not found after extracting $ZipPath"
            }
        }
        Write-Step "Extracted archive to $target"
        return $target
    } finally {
        if (Test-Path -LiteralPath $extractRoot) {
            Remove-Item -LiteralPath $extractRoot -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
}

function Expand-LlamaArchive {
    param([string]$ZipPath, [string]$TargetDir)
    $target = Expand-ZipArchive -ZipPath $ZipPath -TargetDir $TargetDir -RequiredFiles @('llama-cli.exe')
    return (Join-Path $target 'llama-cli.exe')
}

function Quote-Arg {
    param([string]$Value)
    if ($null -eq $Value) { return '""' }
    if ($Value.Length -gt 0 -and $Value -notmatch '[\s"]') { return $Value }
    $sb = New-Object System.Text.StringBuilder
    [void]$sb.Append('"')
    $backslashes = 0
    foreach ($ch in $Value.ToCharArray()) {
        if ($ch -eq '\') {
            $backslashes++
            continue
        }
        if ($ch -eq '"') {
            if ($backslashes -gt 0) { [void]$sb.Append(('\' * ($backslashes * 2 + 1))) }
            else { [void]$sb.Append('\') }
            [void]$sb.Append('"')
            $backslashes = 0
            continue
        }
        if ($backslashes -gt 0) {
            [void]$sb.Append(('\' * $backslashes))
            $backslashes = 0
        }
        [void]$sb.Append($ch)
    }
    if ($backslashes -gt 0) { [void]$sb.Append(('\' * ($backslashes * 2))) }
    [void]$sb.Append('"')
    return $sb.ToString()
}

function Invoke-CapturedProcess {
    param(
        [string]$FilePath,
        [string[]]$Arguments,
        [string]$WorkingDirectory,
        [int]$TimeoutSeconds
    )
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = $FilePath
    $psi.Arguments = (($Arguments | ForEach-Object { Quote-Arg $_ }) -join ' ')
    $psi.WorkingDirectory = $WorkingDirectory
    $psi.UseShellExecute = $false
    $psi.CreateNoWindow = $true
    $psi.RedirectStandardInput = $true
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $true
    $psi.StandardOutputEncoding = [Text.Encoding]::UTF8
    $psi.StandardErrorEncoding = [Text.Encoding]::UTF8

    $process = New-Object System.Diagnostics.Process
    $process.StartInfo = $psi
    $watch = [Diagnostics.Stopwatch]::StartNew()
    [void]$process.Start()
    try { $process.StandardInput.Close() } catch { }
    $outTask = $process.StandardOutput.ReadToEndAsync()
    $errTask = $process.StandardError.ReadToEndAsync()
    $finished = $process.WaitForExit($TimeoutSeconds * 1000)
    if (-not $finished) {
        try { $process.Kill() } catch { }
        $watch.Stop()
        $process.Dispose()
        throw "Process timed out after $TimeoutSeconds s: $FilePath"
    }
    $process.WaitForExit()
    $watch.Stop()
    $stdout = $outTask.GetAwaiter().GetResult()
    $stderr = $errTask.GetAwaiter().GetResult()
    $exitCode = $process.ExitCode
    $process.Dispose()
    return [pscustomobject]@{
        ExitCode       = $exitCode
        StdOut         = $stdout
        StdErr         = $stderr
        ElapsedSeconds = [math]::Round($watch.Elapsed.TotalSeconds, 3)
    }
}

$envNames = @(
    'TEMP', 'TMP', 'TMPDIR', 'HOME', 'CURL_HOME',
    'XDG_CACHE_HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME',
    'HF_HOME', 'HF_HUB_CACHE', 'HUGGINGFACE_HUB_CACHE', 'TRANSFORMERS_CACHE',
    'HF_HUB_DISABLE_TELEMETRY', 'DO_NOT_TRACK',
    'LLAMA_CACHE', 'PIP_CACHE_DIR', 'TORCH_HOME', 'NO_COLOR',
    'CUDA_CACHE_DISABLE', 'CUDA_CACHE_PATH', 'PYTHONUTF8', 'PYTHONIOENCODING'
)
