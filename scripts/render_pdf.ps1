# Actualiza el modulo y genera el PDF de una solicitud en docs\<ref>.pdf
# Uso: .\scripts\render_pdf.ps1 SR/0001
param([string]$Ref = "SR/0001")
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;" + $env:Path
Set-Location (Split-Path $PSScriptRoot)
$db = "--db_host=db", "--db_user=odoo", "--db_password=odoo"

docker compose exec -T odoo odoo -d portfolio -u service_request --stop-after-init --http-port=8070 @db 2>&1 |
    Select-String -Pattern "ERROR|CRITICAL" | Select-Object -Last 5
# El servidor en marcha no ve los campos nuevos hasta reiniciarse.
docker compose restart odoo | Out-Null
Start-Sleep 5

$py = @"
rec = env['service.request'].search([('name', '=', '$Ref')])
pdf, _ = env['ir.actions.report']._render_qweb_pdf('service_request.action_report_service_request', rec.ids)
open('/tmp/report.pdf', 'wb').write(pdf)
print('PDF bytes', len(pdf))
"@
docker compose exec -T odoo rm -f /tmp/report.pdf
$py | docker compose exec -T odoo odoo shell -d portfolio --no-http @db 2>&1 |
    Select-String -Pattern "PDF bytes|Error|Traceback" | Select-Object -Last 8

New-Item -ItemType Directory -Force docs | Out-Null
$out = "docs/" + ($Ref -replace '/', '-') + ".pdf"
docker compose cp odoo:/tmp/report.pdf $out 2>$null
if ($LASTEXITCODE -eq 0) { "Saved $out" } else { "No PDF: see the error above" }
