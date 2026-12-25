# 一键重新导出本地双站数据、打包 Worker 并部署到 Cloudflare Pages
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$CloudDir = Join-Path $Root "cloudflare-pages"
Set-Location $Root
$env:PYTHONUTF8 = "1"
if (-not $env:HTTPS_PROXY) {
  $ie = Get-ItemProperty "HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings" -ErrorAction SilentlyContinue
  if ($ie.ProxyEnable -eq 1 -and $ie.ProxyServer) {
    $proxy = if ($ie.ProxyServer -match "^https?://") { $ie.ProxyServer } else { "http://$($ie.ProxyServer)" }
    $env:HTTP_PROXY = $proxy
    $env:HTTPS_PROXY = $proxy
  }
}

Write-Host "[1/5] Exporting US/JP datasets & optimizing images..." -ForegroundColor Cyan
python (Join-Path $CloudDir "scripts\export_data.py")
python (Join-Path $CloudDir "scripts\build_d1_sql.py")

Write-Host "[2/5] Bundling & verifying _worker.js..." -ForegroundColor Cyan
node (Join-Path $CloudDir "scripts\bundle_worker.mjs")
node (Join-Path $CloudDir "scripts\verify_parity.mjs")
Copy-Item (Join-Path $CloudDir "build\_worker.js") (Join-Path $CloudDir "public\_worker.js") -Force

Set-Location $CloudDir
$Wrangler = if (Test-Path ".\node_modules\.bin\wrangler.cmd") { ".\node_modules\.bin\wrangler.cmd" } else { "npx.cmd" }
$WPrefix = if ($Wrangler -eq "npx.cmd") { @("--yes", "wrangler") } else { @() }

Write-Host "[3/5] Uploading US read-only snapshots to Cloudflare KV..." -ForegroundColor Cyan
& $Wrangler @WPrefix kv key put "us:base.gz" --namespace-id "7a96b286045f4d05b7460c1583654a15" --path "build\kv_us_base.json.gz" --remote
& $Wrangler @WPrefix kv key put "us:history.gz" --namespace-id "7a96b286045f4d05b7460c1583654a15" --path "build\kv_us_history.json.gz" --remote

Write-Host "[4/5] Syncing JP & US state to Cloudflare D1..." -ForegroundColor Cyan
Get-ChildItem "build\d1_sql\*.sql" | Sort-Object Name | ForEach-Object {
  Write-Host "  -> Executing $($_.Name)..."
  & $Wrangler @WPrefix d1 execute blueocean-workbench-db --remote --file $_.FullName
}

Write-Host "[5/5] Deploying to Cloudflare Pages (blueocean-workbench)..." -ForegroundColor Cyan
& $Wrangler @WPrefix pages deploy public --project-name blueocean-workbench --branch main

Write-Host "Done! https://blueocean-workbench.pages.dev" -ForegroundColor Green
