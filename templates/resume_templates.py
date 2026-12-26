RESUME_TEMPLATES = {
    "Modern": {
        "accent": "#4f46e5",
        "text": "#1e293b",
        "muted": "#475569",
        "heading": "Noto Sans",
        "compact": False,
        "layout": "modern",
        "font_size": 9.5,
        "left_width": 1.0,
    },
    "Professional": {
        "accent": "#111827",
        "text": "#111827",
        "muted": "#374151",
        "heading": "Georgia",
        "compact": False,
        "layout": "classic",
        "font_size": 10,
        "left_width": 1.0,
    },
    "Compact": {
        "accent": "#334155",
        "text": "#1e293b",
        "muted": "#475569",
        "heading": "Noto Sans",
        "compact": True,
        "layout": "one_column_compact",
        "font_size": 8.8,
        "left_width": 1.0,
    },
}


def get_template_names():
    return list(RESUME_TEMPLATES)


def get_template(template_name):
    return RESUME_TEMPLATES.get(template_name, RESUME_TEMPLATES["Professional"])
