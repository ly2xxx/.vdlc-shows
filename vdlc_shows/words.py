"""What a script book says around the script, in each language. A show can say any of it its own way: [book.<language>.words] in its show.toml."""
from __future__ import annotations

import re

WORDS = {
    "en": {
        "show": "", "host": "",   # the show's own names, unless it has others in this language
        "about": "Episode {episode}. About {time}, in {segments} segments. {times}", "recorded": "Times are recorded.", "estimated": "Times are estimated.",
        "footer": "{show}, {episode}", "host_title": "The host: {host}", "span": "{start} to {end}", "more": " (continued)",
        "hook": "Hook: ", "card": "Card: ", "speaker": "{host}, {mood}", "beat": "[{beat}]", "end_card": "End card: ",
        "happy": "happy", "excited": "excited", "shock": "shock", "deadpan": "deadpan",
        "adaptation": "Adaptation notes", "adaptation_intro": "", "column_en": "English", "column_zh": "Chinese", "column_why": "Why",
        "facts": "Fact sheet", "read": "Read from the feeds at {fetched}.", "facts_intro": "",
    },
    "zh": {
        "show": "", "host": "",
        "about": "本期：{episode} · 主持：{host} · 约 {time} · {segments} 段 · 中文（普通话）。{times}", "recorded": "时间码跟配音走。", "estimated": "时间码是估算的，以配音为准。",
        "footer": "{show} · {episode}", "host_title": "主持人：{host}", "span": "{start}–{end}", "more": "（续）",
        "hook": "钩子：", "card": "屏幕：", "speaker": "{host}（{mood}）", "beat": "[{beat}]", "end_card": "片尾卡片：",
        "happy": "开心", "excited": "兴奋", "shock": "震惊", "deadpan": "冷面",
        "adaptation": "改编说明", "adaptation_intro": "同一个事实，换成中国观众一听就懂的笑点。", "column_en": "英文版", "column_zh": "中文版", "column_why": "为什么",
        "facts": "事实核对表", "read": "获取时间：{fetched}。", "facts_intro": "以下是新闻的英文原文，没有翻译，方便逐条核对。",
    },
}
# What a text of the book may have in braces, and the book fills in.
PLACES = ("show", "host", "episode", "title", "time", "segments", "times", "voice", "start", "end", "mood", "beat", "fetched", "source", "rule")
BEATS = {"zh": (("cheers and applause", "欢呼和掌声"), ("big laugh", "全场爆笑"), ("laugh", "观众笑"), ("applause", "掌声"), ("cheer", "欢呼"), ("groan", "一片哀嚎"),
                ("gasp", "全场倒吸一口凉气"), ("shout", "观众喊叫"), ("roar", "全场沸腾"), ("rimshot", "咚哒嚓"), ("trombone", "悲伤长号"), ("air horn", "汽笛喇叭"),
                ("error chime", "错误提示音"), ("dial-up", "拨号上网声"))}


def reaction(says: str, language: str) -> str:
    """The room's reaction in the book's language. The scripts have it in English, because the sounds are looked up by it."""
    return next((words for sound, words in BEATS.get(language, ()) if sound in says.casefold()), says)


def fill(text: str, values: dict) -> str:
    """The text with each {place} that has a value filled in."""
    return re.sub(r"\{(\w+)\}", lambda m: str(values.get(m[1], m[0])), text)


def places(text: str) -> list[str]:
    """What stands in braces in the text and is no place the book knows."""
    return [name for name in re.findall(r"\{(.*?)\}", text) if name not in PLACES]
