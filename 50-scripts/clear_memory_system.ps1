param(
  [string]$Root = ([System.IO.Path]::Combine([Environment]::GetFolderPath('MyDocuments'), 'MemoryVault')),
  [string]$ConfirmPhrase = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

if ($ConfirmPhrase -ne "ERASE_MEMORYVAULT") {
  throw "Refusing to run. Pass -ConfirmPhrase ERASE_MEMORYVAULT explicitly."
}

$expectedRoot = [System.IO.Path]::Combine([Environment]::GetFolderPath('MyDocuments'), 'MemoryVault')
$resolvedRoot = (Resolve-Path -LiteralPath $Root).Path
if ($resolvedRoot -ne $expectedRoot) {
  throw "Refusing to run. Root must exactly match: $expectedRoot"
}

$targets = @(
  (Join-Path $resolvedRoot "10-raw"),
  (Join-Path $resolvedRoot "20-wiki"),
  (Join-Path $resolvedRoot "40-state")
)

foreach ($target in $targets) {
  if (Test-Path -LiteralPath $target) {
    Remove-Item -LiteralPath $target -Recurse -Force
  }
}

$dirs = @(
  (Join-Path $resolvedRoot "10-raw\chats\codex"),
  (Join-Path $resolvedRoot "10-raw\chats\claudecode"),
  (Join-Path $resolvedRoot "10-raw\notes\inbox"),
  (Join-Path $resolvedRoot "10-raw\notes\imported"),
  (Join-Path $resolvedRoot "10-raw\sources\external"),
  (Join-Path $resolvedRoot "20-wiki\profile"),
  (Join-Path $resolvedRoot "20-wiki\preferences"),
  (Join-Path $resolvedRoot "20-wiki\style"),
  (Join-Path $resolvedRoot "20-wiki\truths"),
  (Join-Path $resolvedRoot "20-wiki\entities"),
  (Join-Path $resolvedRoot "20-wiki\relations"),
  (Join-Path $resolvedRoot "20-wiki\episodes"),
  (Join-Path $resolvedRoot "40-state"),
  (Join-Path $resolvedRoot "40-state\runs"),
  (Join-Path $resolvedRoot "40-state\read-sessions")
)

foreach ($dir in $dirs) {
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
}

$stateFiles = @{
  (Join-Path $resolvedRoot "40-state\manifest.jsonl") = ""
  (Join-Path $resolvedRoot "40-state\promotion-candidates.jsonl") = ""
  (Join-Path $resolvedRoot "40-state\capture-candidates.jsonl") = ""
  (Join-Path $resolvedRoot "40-state\compile-journal.md") = "# Compile Journal`n`n"
  (Join-Path $resolvedRoot "40-state\compile-run-template.md") = "---`ntype: compile-run-template`ngraph-excluded: true`nupdated: reset`n---`n# Compile Run Template`n"
  (Join-Path $resolvedRoot "40-state\compile-register-template.md") = "---`ntype: compile-register-template`ngraph-excluded: true`nupdated: reset`n---`n# Compile Register Template`n"
  (Join-Path $resolvedRoot "40-state\organize-queue.md") = "---`ntype: compile-queue`nupdated: ""reset""`ngraph-excluded: true`n---`n# Compile Queue`n`n- No dirty raw items.`n"
}

foreach ($pair in $stateFiles.GetEnumerator()) {
  Set-Content -LiteralPath $pair.Key -Value $pair.Value -Encoding UTF8
}

Write-Output "MemoryVault has been cleared and reset to an empty state."
