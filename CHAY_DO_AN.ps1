param([switch]$SearchOnly, [switch]$LightModel)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (!(Test-Path $python)) { throw 'Chua co .venv. Xem README.md de cai dat.' }
$env:DOAN2_CHAT_MODE = if ($SearchOnly) { 'search' } else { 'ollama' }
$env:DOAN2_CHAT_MODEL = if ($LightModel) { 'qwen2.5:3b' } else { 'qwen2.5:7b' }
& $python manage.py check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (!$SearchOnly) {
    & $python manage.py check_chat_backend --ping
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Ollama chua san sang; he thong se dung tra cuu khi AI loi.' }
}
& $python manage.py runserver 127.0.0.1:8000
