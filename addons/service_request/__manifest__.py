{
    "name": "Service Requests",
    "version": "19.0.1.2.0",
    "summary": "Track customer service requests from intake to delivery",
    "category": "Services",
    "author": "[Tu nombre]",
    "license": "LGPL-3",
    "depends": ["base", "mail", "portal"],
    "data": [
        "security/ir.model.access.csv",
        "security/service_request_security.xml",
        "data/sequence.xml",
        "report/service_request_report.xml",
        "views/service_request_views.xml",
        "views/portal_templates.xml",
    ],
    "demo": [
        "demo/service_request_demo.xml",
    ],
    "application": True,
    "installable": True,
}
