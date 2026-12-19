# Prueba los permisos por perfil contra el servidor (no la interfaz) y deshace todo al final.
# Uso: Get-Content scripts\check_permissions.py | docker compose exec -T odoo odoo shell -d portfolio --no-http --db_host=db --db_user=odoo --db_password=odoo
from odoo.exceptions import AccessError

results = []


def check(label, fn, expect_ok):
    try:
        with env.cr.savepoint():
            fn()
        ok = True
    except AccessError:
        ok = False
    status = "PASS" if ok == expect_ok else "FAIL"
    results.append(status)
    print(f"[{status}] {label}: {'allowed' if ok else 'blocked'}")


demo = env.ref("base.user_demo")
admin = env.ref("base.user_admin")
Tech = env["service.request"].with_user(demo)
Mgr = env["service.request"].with_user(admin)

visible = Tech.search([])
print("Technician sees:", sorted(visible.mapped("name")),
      "| all:", sorted(env["service.request"].search([]).mapped("name")))
results.append("PASS" if all(r.user_id in (demo, env["res.users"]) for r in visible) else "FAIL")

free = Tech.search([("user_id", "=", False)], limit=1)
own = Tech.search([("user_id", "=", demo.id)], limit=1)
other = env["service.request"].search([("user_id", "=", admin.id)], limit=1)

check("Technician reads a request assigned to someone else",
      lambda: other.with_user(demo).read(["name"]), False)
check("Technician takes an unassigned request", lambda: free.action_assign_to_me(), True)
check("Technician reassigns own request to the manager",
      lambda: own.write({"user_id": admin.id}), False)
check("Technician creates a request assigned to the manager",
      lambda: Tech.create({"customer_id": admin.partner_id.id, "user_id": admin.id}), False)
check("Technician starts own request", lambda: own.action_start(), True)
check("Technician cancels own request", lambda: own.action_cancel(), False)
check("Technician deletes own request", lambda: own.unlink(), False)
check("Technician reads the audit log",
      lambda: env["service.request.audit"].with_user(demo).search([]), False)
check("Technician writes to the audit log",
      lambda: env["service.request.audit"].with_user(demo).create({"action": "update"}), False)

check("Manager reassigns a request", lambda: own.with_user(admin).write({"user_id": admin.id}), True)
check("Manager cancels a request", lambda: Mgr.browse(own.id).action_cancel(), True)
check("Manager edits an audit entry",
      lambda: env["service.request.audit"].with_user(admin).search([], limit=1).write({"new_value": "x"}), False)

# Lo que queda en la bitacora tras una secuencia real
req = Tech.create({"customer_id": admin.partner_id.id, "subject": "Audit demo"})
req.write({"priority": "2"})
req.action_start()
line = req.line_ids.create({"request_id": req.id, "name": "Check cables", "hours": 1})
line.write({"is_done": True})
Mgr.browse(req.id).write({"user_id": admin.id})
ref = req.name
Mgr.browse(req.id).unlink()
for a in env["service.request.audit"].search([("request_ref", "=", ref)], order="id"):
    print(f"   {a.request_ref:8} {a.user_id.name:14} {a.action:7} {a.field_label or '':12} {a.old_value or ''} -> {a.new_value or ''}")

print("SUMMARY:", results.count("PASS"), "passed,", results.count("FAIL"), "failed")
env.cr.rollback()
