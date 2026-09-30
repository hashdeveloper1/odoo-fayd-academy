{
    "name": "أكاديمية فيض — Fayd Academy",
    "version": "20.0.1.0.0",
    "category": "Education",
    "summary": "Standalone Quran, Arabic & Islamic Academy Platform (Public Site, Student Portal, Teacher Portal & Admin ERP)",
    "description": """
Fayd Academy (أكاديمية فيض) — Complete Odoo 20 Community Platform:
- Pure @http.route Public Website (/, /tracks, /teachers, /packages, /booking, /contact, /login, /staff-login)
- 100% White-Label Dedicated Student & Parent Portal (/student) with Winding Duolingo SVG Map & Circular Avatar Profile
- 100% White-Label Dedicated Teacher Portal (/teacher) with Quick Session, Report Form, 24h Lock & Progress Unlock
- Complete Admin Backend (19 Models, OWL 3 KPI Dashboard, Arabic PDF Reports & Certificates)
    """,
    "author": "Fayd Academy",
    "license": "LGPL-3",
    "depends": ["base", "web", "mail", "portal"],
    "data": [
        "security/fayd_security.xml",
        "security/ir.access.csv",
        "data/fayd_sequences.xml",
        "data/fayd_seed_data.xml",
        "report/fayd_reports.xml",
        "views/fayd_admin_views.xml",
        "views/fayd_public_templates.xml",
        "views/fayd_error_templates.xml",
        "views/fayd_student_templates.xml",
        "views/fayd_teacher_templates.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "fayd_academy/static/src/dashboard/fayd_dashboard.css",
            "fayd_academy/static/src/dashboard/fayd_dashboard.xml",
            "fayd_academy/static/src/dashboard/fayd_dashboard.js",
        ],
    },
    "installable": True,
    "application": True,
    "auto_install": False,
}
