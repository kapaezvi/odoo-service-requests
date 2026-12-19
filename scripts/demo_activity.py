# Simula un dia de trabajo real para que la bitacora y el chatter tengan historia.
# Se ejecuta despues de reset_db.ps1 (lo hace screenshots.ps1) y SI guarda los cambios.
# No toca SR/0004: se queda libre para la captura de "Assign to Me".
from datetime import timedelta

demo = env.ref("base.user_demo")
admin = env.ref("base.user_admin")
SR = env["service.request"]

# Marc Demo (tecnico) trabaja en su solicitud
cakes = SR.with_user(demo).browse(env.ref("service_request.demo_request_2").id)
cakes.action_start()
cakes.write({"line_ids": [
    (0, 0, {"name": "Build pre-order form with pickup slots", "hours": 2.5}),
    (0, 0, {"name": "Test order flow with the bakery staff", "hours": 1}),
]})
cakes.line_ids[0].write({"is_done": True})
cakes.message_post(body="Pickup slots defined with the owner: 8-11 AM and 3-6 PM.",
                   message_type="comment", subtype_xmlid="mail.mt_note")

# Mitchell Admin (manager) avanza y reorganiza
printers = SR.with_user(admin).browse(env.ref("service_request.demo_request_1").id)
printers.line_ids.filtered(lambda l: "drivers" in l.name).write({"is_done": True})
printers.write({"due_date": printers.due_date + timedelta(days=2)})

wifi = SR.with_user(admin).browse(env.ref("service_request.demo_request_portal").id)
wifi.write({"priority": "1"})

# Un duplicado que el manager borra: queda en la bitacora aunque la solicitud ya no exista
dup = SR.with_user(demo).create({
    "subject": "Printers not working (duplicate)",
    "customer_id": env.ref("service_request.demo_partner_harbor").id,
})
dup.with_user(admin).unlink()

env.cr.commit()
print("activity done:", env["service.request.audit"].search_count([]), "audit entries")
