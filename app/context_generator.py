import json

from app.constants import CORE_CHARACTER_KEYS
from app.money import format_money_summary


def build_character_context(character, entries, build_3r_tasks):
    knowledge = {x["id"]: x for x in entries}
    parts = [f"# {character.get('name', character['id'])}", ""]
    if (
        character.get("age")
        or character.get("gender")
        or character.get("species")
        or character.get("bodyDescription")
        or character.get("clothingDescription")
    ):
        parts.append("## 外貌描述")
        body_lines = []
        if character.get("age"):
            body_lines.append(f"- 年龄：{character['age']}")
        if character.get("gender"):
            body_lines.append(f"- 性别：{character['gender']}")
        if character.get("species"):
            body_lines.append(f"- 种族：{character['species']}")
        if character.get("bodyDescription"):
            body_lines.append(f"- 身体补充：{character['bodyDescription']}")
        if body_lines:
            parts += ["### 身体", "\n".join(body_lines), ""]
        if character.get("clothingDescription"):
            parts += ["### 服装", character["clothingDescription"], ""]
    if character.get("personalityDescription") or character.get("description"):
        parts += ["## 性格描述", character.get("personalityDescription") or character.get("description", ""), ""]
    if character.get("personalHistory"):
        parts += ["## 个人经历", character["personalHistory"], ""]
    if character.get("speechStyle"):
        parts += ["## 说话风格", character["speechStyle"], ""]
    if character.get("dnd3r"):
        parts += format_3r_context(character.get("dnd3r", {}), build_3r_tasks)
    extra = {k: v for k, v in character.items() if k not in CORE_CHARACTER_KEYS}
    if extra:
        parts.append("## 扩展设定")
        for key, value in extra.items():
            label = key
            if isinstance(value, (list, tuple)):
                parts.append(f"### {label}")
                for item in value:
                    parts.append(f"- {item}")
            elif isinstance(value, dict):
                parts.append(f"### {label}")
                parts.append(json.dumps(value, ensure_ascii=False, indent=2))
            else:
                parts.append(f"- **{label}**：{value}")
        parts.append("")
    parts.append("## 已知信息")
    for knowledge_id in character.get("knows", []):
        item = knowledge.get(knowledge_id)
        if item:
            parts.append(
                f"- **{item.get('title', knowledge_id)}**"
                f"（{item.get('category', '未分类')} / L{item.get('level', 1)}）：{item.get('content', '')}"
            )
        else:
            parts.append(f"- 缺失知识条目：{knowledge_id}")
    parts.append("")
    if character.get("misunderstandings"):
        parts.append("## 误解")
        for item in character["misunderstandings"]:
            parts.append(f"- {item}")
        parts.append("")
    if character.get("unknown"):
        parts.append("## 不知道的信息")
        parts.append("角色不应主动表现出知道以下信息：")
        for knowledge_id in character["unknown"]:
            item = knowledge.get(knowledge_id)
            title = item.get("title", knowledge_id) if item else knowledge_id
            parts.append(f"- {title}")
        parts.append("")
    return "\n".join(parts)


def format_3r_context(data, build_3r_tasks):
    labels = [
        ("race", "种族"),
        ("classes", "职业"),
        ("feats", "专长"),
        ("spells", "魔法"),
        ("items", "物品"),
    ]
    parts = ["## 3R 规则栏位"]
    has_content = False
    if data.get("wealth"):
        has_content = True
        parts.append("### 财产")
        parts.append(f"- {format_money_summary(data.get('wealth', 0))}")
    for key, label in labels:
        values = data.get(key, [])
        if isinstance(values, str):
            values = [values]
        values = [str(x) for x in values if str(x).strip()]
        if values:
            has_content = True
            parts.append(f"### {label}")
            parts.extend(f"- {x}" for x in values)
    if has_content:
        parts.append("")
        parts.extend(build_3r_tasks(data))
        parts.append("")
        return parts
    return []
