"""What only Test Night needs of a script."""

CARDS = {"title": {"title": 28, "subtitle?": 60},
         "stat": {"big": 7, "label": 60},
         "list": {"title": 28, "items": (2, 4, 30)},
         "score": {"away": {"name": 14, "score": int}, "home": {"name": 14, "score": int}, "note?": 40},
         "calendar": {"good": 30, "avoid": 30}}
HOOK = 40


def problems(script, facts, language):
    return ["Pip never says teapot"] if any("teapot" in line["text"].lower() for segment in script["segments"] for line in segment["lines"]) else []
