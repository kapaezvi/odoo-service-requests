# Borra la base "portfolio" y la crea de nuevo con datos demo y el modulo instalado.
# Uso: .\scripts\reset_db.ps1
$env:Path = "C:\Program Files\Docker\Docker\resources\bin;" + $env:Path
Set-Location (Split-Path $PSScriptRoot)
$db = "--db_host=db", "--db_user=odoo", "--db_password=odoo"

docker compose exec -T db dropdb -U odoo --force --if-exists portfolio
docker compose exec -T odoo odoo -d portfolio -i service_request --with-demo --stop-after-init --http-port=8070 @db 2>&1 |
    Select-String -Pattern "ERROR|CRITICAL|Traceback|Modules loaded" | Select-Object -Last 10

# La base creada por terminal guarda el puerto 8070; el PDF necesita el 8069.
docker compose exec -T db psql -U odoo -d portfolio -q -c "update ir_config_parameter set value='http://localhost:8069' where key='web.base.url'; insert into ir_config_parameter (key, value, create_date, write_date) values ('report.url','http://localhost:8069', now(), now()) on conflict (key) do update set value=excluded.value;"

docker compose restart odoo | Out-Null
"Listo: http://localhost:8069 (admin/admin, portal/portal). El primer login puede dar 400: repetirlo."
