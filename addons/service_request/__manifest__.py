{
    "name": "Service Requests",
    "version": "19.0.1.1.0",
    "summary": "Track customer service requests from intake to delivery",
    "category": "Services",
    "author": "[Tu nombre]",
    "license": "LGPL-3",
    "depends": ["base", "mail"],
    "data": [
        "security/ir.model.access.csv",
        "data/sequence.xml",
        "report/service_request_report.xml",
        "views/service_request_views.xml",
    ],
    "demo": [
        "demo/service_request_demo.xml",
    ],
    "application": True,
    "installable": True,
}
