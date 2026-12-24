# Viral Shorts Studio: installer for Windows 10 and 11.
#   powershell -ExecutionPolicy Bypass -File install.ps1           show what is missing, ask once, install it
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Check    only look, change nothing
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Yes      install without asking
# Everything goes into the .tools folder next to this file. The only thing outside it: one small text file for each AI assistant on this
# computer, so it can find the studio in any chat. It never asks for an administrator, and it is safe to run again.
param([switch]$Check, [switch]$Yes)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$Here = $PSScriptRoot
$T = Join-Path $Here ".tools"
$Py = Join-Path $T "venv\Scripts\python.exe"
$Uv = Join-Path $T "uv\uv.exe"
$Req = Join-Path $Here "requirements.txt"
$Done = Join-Path $T "installed.txt"
$env:UV_PYTHON_INSTALL_DIR = Join-Path $T "python"
$env:UV_CACHE_DIR = Join-Path $T "cache"
$Blender = @("https://mirror.clarkson.edu/blender/release/Blender5.2/blender-5.2.3-windows-x64.zip", "https://mirrors.dotsrc.org/blender/release/Blender5.2/blender-5.2.3-windows-x64.zip")   # official mirrors, checked by checksum
$BlenderSize = 405839452
$BlenderSha = "723f08a4401502561eb763cdeacf8745b31e5f3f154d287d3830d97cf75dc2fb"
$Kokoro = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"

function Size($p) { if (Test-Path -LiteralPath $p) { (Get-Item -LiteralPath $p).Length } else { 0 } }
function PackagesOk { (Test-Path -LiteralPath $Py) -and (Test-Path -LiteralPath $Done) -and ((Get-FileHash -LiteralPath $Req).Hash -eq (Get-FileHash -LiteralPath $Done).Hash) }
function VoiceOk { ((Size (Join-Path $T "kokoro-v1.0.onnx")) -eq 325532387) -and ((Size (Join-Path $T "voices-v1.0.bin")) -eq 28214398) }
function WordsOk { (Test-Path -LiteralPath (Join-Path $T "whisper.ok")) -and [bool](Get-ChildItem -LiteralPath (Join-Path $T "whisper") -Recurse -Filter model.bin -ErrorAction SilentlyContinue) }
function LinksOk { Test-Path -LiteralPath (Join-Path $T "venv\Scripts\yt-dlp.exe") }
function BlenderOk {
  $found = @()
  if ($env:VSS_BLENDER) { $found += $env:VSS_BLENDER }
  $found += Get-ChildItem -Path (Join-Path $T "blender*\blender.exe") -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }
  foreach ($base in @($env:ProgramFiles, $env:LOCALAPPDATA)) {
    if ($base) { $found += Get-ChildItem -Path (Join-Path $base "Blender Foundation\Blender *\blender.exe") -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName } }
  }
  foreach ($b in $found) {
    $v = (& $b --version | Select-Object -First 1)
    if ($v -match "Blender (\d+)\." -and [int]$Matches[1] -ge 5) { return $true }
  }
  return $false
}
function Run($exe) {   # a program that fails must stop the step, PowerShell does not do that by itself
  & $exe @args
  if ($LASTEXITCODE -ne 0) { throw "$(Split-Path $exe -Leaf) stopped with code $LASTEXITCODE" }
}
function Get-Exact($url, $file, $size) {
  if ((Size $file) -eq $size) { return }
  Run "curl.exe" -L --fail --retry 3 -C - -o "$file.part" $url
  if ((Size "$file.part") -ne $size) { throw "The download of $(Split-Path $file -Leaf) came out the wrong size." }
  Move-Item -LiteralPath "$file.part" -Destination $file
}

Write-Host "`nViral Shorts Studio`n"
$parts = @(
  @{ name = "Python and its packages"; ok = (PackagesOk); size = "about 600 MB" },
  @{ name = "The free narrator voice, Kokoro"; ok = (VoiceOk); size = "354 MB" },
  @{ name = "Word timing, Whisper"; ok = (WordsOk); size = "about 480 MB" },
  @{ name = "Reading channels, yt-dlp"; ok = (LinksOk); size = "about 120 MB" },
  @{ name = "Blender 5, only for the blocky 3D look"; ok = (BlenderOk); size = "406 MB, 1 GB on disk" })
foreach ($p in $parts) { if ($p.ok) { Write-Host "  ready    $($p.name)" } else { Write-Host "  missing  $($p.name)  ($($p.size))" } }
Write-Host ""
function What-Now($missing) {
  Push-Location $Here; & $Py -m vss connect; Pop-Location
  $but = if ($missing) { ", except: $missing" } else { "" }
  Write-Host ""
  Write-Host "READY$but. The studio is in $Here"
  Write-Host "Assistant: the person is waiting for you. Read $Here\docs\START.md from step 1, and ask in this same chat: What do you want to build?"
  Write-Host "           They don't have to open a folder or type a command."
  if ($missing) { Write-Host "           Tell them in one sentence what is missing." }
  Write-Host "Person:    tell your AI assistant what you want to build."
}
if (-not ($parts | Where-Object { -not $_.ok })) { Write-Host "Everything is installed."; if (-not $Check) { What-Now }; exit 0 }
if ($Check) { exit 1 }
if (-not $Yes) { $a = Read-Host "Install what is missing? It is all free. (y/n)"; if ($a -notmatch "^(y|yes)$") { Write-Host "Nothing was changed."; exit 0 } }
New-Item -ItemType Directory -Force -Path $T | Out-Null
$failed = @()
function Step($name, $work) { Write-Host "`n$name"; try { & $work } catch { Write-Host "  $_"; $script:failed += $name } }

if (-not (PackagesOk)) {
  Step "Python and its packages" {
    if (-not (Test-Path -LiteralPath $Uv)) {
      $env:UV_UNMANAGED_INSTALL = Join-Path $T "uv"
      Run "powershell" -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    }
    if (-not (Test-Path -LiteralPath $Py)) { Run $Uv venv --python 3.12 (Join-Path $T "venv") }
    Run $Uv pip install --python $Py -r $Req
    Copy-Item -LiteralPath $Req -Destination $Done -Force
  }
}
if (-not (VoiceOk)) {
  Step "The narrator voice" {
    Get-Exact "$Kokoro/voices-v1.0.bin" (Join-Path $T "voices-v1.0.bin") 28214398
    Get-Exact "$Kokoro/kokoro-v1.0.onnx" (Join-Path $T "kokoro-v1.0.onnx") 325532387
  }
}
if ((-not (WordsOk)) -and (PackagesOk)) {
  Step "Word timing" {
    Run $Py -c "import sys; from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8', download_root=sys.argv[1])" (Join-Path $T "whisper")
    New-Item -ItemType File -Force -Path (Join-Path $T "whisper.ok") | Out-Null
  }
}
if ((-not (LinksOk)) -and (Test-Path -LiteralPath $Py) -and (Test-Path -LiteralPath $Uv)) {
  Step "Reading channels (only needed to study other channels)" { Run $Uv pip install --python $Py -U "yt-dlp[default,deno]" }
}
if (-not (BlenderOk)) {
  Step "Blender (only the blocky look needs it)" {
    $zip = Join-Path $T "blender.zip"
    try { Get-Exact $Blender[0] $zip $BlenderSize } catch { Get-Exact $Blender[1] $zip $BlenderSize }
    if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $BlenderSha) { Move-Item -LiteralPath $zip -Destination "$zip.bad" -Force; throw "The Blender download is not the original file. It was not opened." }
    Expand-Archive -LiteralPath $zip -DestinationPath $T -Force
    if (-not (BlenderOk)) { throw "Blender does not start on this computer." }
  }
}
Write-Host ""
if ((-not $Yes) -and (PackagesOk) -and -not (Test-Path -LiteralPath (Join-Path $T "google-key.txt"))) { Push-Location $Here; & $Py -m vss key --optional; Pop-Location; Write-Host "" }
if (Test-Path -LiteralPath $Py) { Push-Location $Here; & $Py -m vss doctor; Pop-Location }
if (-not ((PackagesOk) -and (VoiceOk) -and (WordsOk))) {
  Write-Host "`nNOT READY. Still missing:"; $failed | ForEach-Object { Write-Host "  $_" }
  Write-Host "Assistant: run this installer again, it carries on where it stopped. If it fails twice, tell the person what is missing and why. Don't promise a video yet."
  exit 1
}
What-Now ($failed -join "; ")
exit 0
