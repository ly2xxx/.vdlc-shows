"""Where Test Night's stories come from. An invented show for the engine's tests: it reads no feed."""
from vdlc_shows.topics import story

WORDS = "The kettle whistled 7 times on Tuesday, and the neighbours counted every one of them aloud."
NEWS = [{"key": f"test:{n}", "source": "Test Wire", "title": title, "url": f"https://example.com/{n}", "date": f"2026-12-2{n}", "text": [WORDS]}
        for n, title in enumerate(("A Kettle Learns to Whistle", "A Chair Goes on Holiday", "The Lift Wants a Word"), 1)]


def items(made):
    done = {key for marker in made for key in marker.split()[1:]}   # a marker says "2026-12-22 test:1"
    return [item for item in NEWS if item["key"] not in done]


def facts(topic):
    keys = [source.get("key") for source in topic.get("sources", [])]
    return {"sections": [{"title": f"{item['source']}: {item['title']} ({item['date']})", "lines": item["text"]} for item in NEWS if item["key"] in keys]}


def arrange(stories, items, made):
    """The model's stories, or without them every item, newest first."""
    return stories or [story([n], items) for n in sorted(range(1, len(items) + 1), key=lambda n: items[n - 1]["date"], reverse=True)]


def mark(topic, facts, day):
    return " ".join([day, *(source["key"] for source in topic.get("sources", []) if source.get("key"))]) if topic.get("sources") else ""
