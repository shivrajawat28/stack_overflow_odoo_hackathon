{
    "name": "EcoSphere AI",
    "summary": "Intelligent ESG Management Platform",
    "description": """
EcoSphere AI is an enterprise ESG management platform for monitoring,
improving, and reporting environmental, social, and governance performance.
    """,
    "version": "18.0.1.5.0",
    "category": "Productivity/ESG",
    "author": "EcoSphere AI",
    "website": "https://example.com/ecosphere-ai",
    "license": "LGPL-3",
    "depends": [
        "base",
        "hr",
        "mail",
        "web",
    ],
    "data": [
        "security/esg_security.xml",
        "security/ir.model.access.csv",
        "security/esg_record_rules.xml",
        "data/ir_sequence.xml",
        "views/esg_menus.xml",
        "views/esg_environmental_views.xml",
        "views/esg_social_views.xml",
        "views/esg_governance_views.xml",
        "views/esg_department_profile_views.xml",
        "views/hr_department_views.xml",
        "views/res_users_views.xml",
        "views/res_config_settings_views.xml",
        "data/ir_cron.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "ecosphere_ai/static/src/scss/ecosphere_ai.scss",
        ],
    },
    "application": True,
    "installable": True,
}
