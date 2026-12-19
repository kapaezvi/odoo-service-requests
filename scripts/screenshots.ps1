# Base limpia + actividad simulada + capturas en docs\screenshots
# Uso: .\scripts\screenshots.ps1
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;" + $env:Path
Set-Location (Split-Path $PSScriptRoot)

& .\scripts\reset_db.ps1 | Select-Object -Last 1
Start-Sleep 5
Get-Content scripts\demo_activity.py -Raw |
    docker compose exec -T odoo odoo shell -d portfolio --no-http --db_host=db --db_user=odoo --db_password=odoo 2>&1 |
    Select-String -Pattern "activity done|Traceback|Error" | ForEach-Object { $_.Line }
node scripts\screenshots.mjs
