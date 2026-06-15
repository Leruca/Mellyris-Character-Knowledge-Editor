from pathlib import Path

APP_TITLE = "Mellyris-Character-Knowledge-Editor"
DATA_DIR = Path("knowledge_base")
RULES_DIR = Path("rules")
LEGACY_DATA_FILE = Path("knowledge_base.json")
ENTRY_DIR_NAME = "entries"
CHARACTER_DIR_NAME = "characters"
MAP_DIR_NAME = "maps"

RULE_TYPES = {
    "races": {
        "label": "种族",
        "fields": [
            ("name", "名称", "entry"),
            ("category", "分类", "entry"),
            ("source", "来源", "entry"),
            ("abilityAdjustments", "属性调整", "entry"),
            ("size", "体型", "entry"),
            ("speed", "速度/尺", "entry"),
            ("languages", "语言", "entry"),
            ("rules", "结构化规则 JSON", "json"),
            ("description", "描述", "text"),
        ],
    },
    "classes": {
        "label": "职业",
        "fields": [
            ("name", "名称", "entry"),
            ("category", "分类", "entry"),
            ("source", "来源", "entry"),
            ("hitDie", "生命骰", "entry"),
            ("bab", "BAB", "entry"),
            ("saves", "豁免", "entry"),
            ("skillPoints", "技能点/级", "entry"),
            ("rules", "结构化规则 JSON", "json"),
            ("description", "描述", "text"),
        ],
    },
    "feats": {
        "label": "专长",
        "fields": [
            ("name", "名称", "entry"),
            ("category", "分类", "entry"),
            ("source", "来源", "entry"),
            ("prerequisites", "前置条件", "entry"),
            ("rules", "结构化规则 JSON", "json"),
            ("benefit", "效果", "text"),
            ("description", "描述", "text"),
        ],
    },
    "spells": {
        "label": "魔法",
        "fields": [
            ("name", "名称", "entry"),
            ("category", "分类", "entry"),
            ("source", "来源", "entry"),
            ("spellLevel", "等级", "entry"),
            ("school", "学派", "entry"),
            ("castingTime", "施法时间", "entry"),
            ("range", "距离", "entry"),
            ("duration", "持续时间", "entry"),
            ("savingThrow", "豁免", "entry"),
            ("rules", "结构化规则 JSON", "json"),
            ("description", "描述", "text"),
        ],
    },
    "items": {
        "label": "物品",
        "fields": [
            ("name", "名称", "entry"),
            ("category", "分类", "entry"),
            ("source", "来源", "entry"),
            ("price", "价格", "entry"),
            ("weight", "重量/磅", "entry"),
            ("slot", "装备部位", "entry"),
            ("rules", "结构化规则 JSON", "json"),
            ("description", "描述", "text"),
        ],
    },
    "skills": {
        "label": "技能",
        "fields": [
            ("name", "名称", "entry"),
            ("category", "分类", "entry"),
            ("source", "来源", "entry"),
            ("ability", "关键属性", "entry"),
            ("trainedOnly", "需受训", "entry"),
            ("armorCheckPenalty", "受防具检定减值", "entry"),
            ("rules", "结构化规则 JSON", "json"),
            ("description", "描述", "text"),
        ],
    },
}

CORE_CHARACTER_KEYS = {
    "id",
    "name",
    "category",
    "level",
    "location",
    "parent",
    "age",
    "gender",
    "species",
    "description",
    "bodyDescription",
    "clothingDescription",
    "personalityDescription",
    "personalHistory",
    "speechStyle",
    "knows",
    "unknown",
    "misunderstandings",
    "dnd3r",
}

CORE_MAP_KEYS = {
    "id",
    "name",
    "parent",
    "level",
    "description",
    "relatedCharacters",
    "grid",
}
