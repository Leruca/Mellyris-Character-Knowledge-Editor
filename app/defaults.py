def default_data():
    return {
        "schema": 1,
        "entries": [
            {
                "id": "knowledge.tutorial_basic",
                "title": "教程：基础知识条目",
                "category": "教程/基础",
                "parent": "",
                "level": 1,
                "content": "这是一个教程知识条目。知识条目用于记录世界规则、事件、秘密、地点信息、角色关系等事实。",
                "tags": ["教程", "知识"],
                "related": ["character.tutorial"],
            },
            {
                "id": "knowledge.tutorial_parent_child",
                "title": "教程：父子条目",
                "category": "教程/结构",
                "parent": "knowledge.tutorial_basic",
                "level": 2,
                "content": "填写 parent 字段后，条目会挂在父条目下面。知识条目的 level 会根据 parent 自动推导。",
                "tags": ["教程", "父子结构"],
                "related": ["knowledge.tutorial_basic"],
            },
            {
                "id": "knowledge.tutorial_character_view",
                "title": "教程：角色视角",
                "category": "教程/角色扮演",
                "parent": "knowledge.tutorial_basic",
                "level": 2,
                "content": "角色的 knows 表示这个角色知道的知识；unknown 表示这个角色不应主动表现出知道的知识。生成角色扮演上下文时会按这些字段输出。",
                "tags": ["教程", "角色视角"],
                "related": ["character.tutorial"],
            },
        ],
        "characters": [
            {
                "id": "character.tutorial",
                "name": "教程角色",
                "category": "教程/角色",
                "parent": "",
                "level": 1,
                "age": "示例年龄",
                "gender": "示例性别",
                "species": "示例种族",
                "bodyDescription": "这里填写身体、发型、体型等外貌信息。",
                "clothingDescription": "这里填写服装、饰品、装备外观等信息。",
                "personalityDescription": "这里填写角色的性格倾向、价值观、习惯性反应。",
                "personalHistory": "这里填写角色经历。可以写成摘要，也可以写成长段。",
                "speechStyle": "这里填写角色说话风格，例如句式、语气、是否主动提问、是否回避某类话题。",
                "knows": ["knowledge.tutorial_basic", "knowledge.tutorial_parent_child"],
                "unknown": ["knowledge.tutorial_character_view"],
                "misunderstandings": [
                    "这里填写角色对某条知识的误解。"
                ],
                "exampleExtraField": [
                    "扩展 JSON 可以自由添加任何字段。",
                    "例如目标、禁忌、口头禅、战斗风格等。"
                ],
            }
        ],
    }


def default_rules():
    return {
        "schema": 1,
        "rules": [
            {
                "id": "rule.race.example",
                "type": "races",
                "name": "示例种族",
                "category": "3R/种族",
                "source": "3R 玩家手册",
                "abilityAdjustments": "例：力量 +2，智力 -2",
                "size": "中型",
                "speed": "30尺",
                "languages": "通用语",
                "description": "这里填写种族特性、属性调整、体型、速度、语言等参考内容。",
            },
            {
                "id": "rule.class.example",
                "type": "classes",
                "name": "示例职业",
                "category": "3R/职业",
                "source": "3R 玩家手册",
                "hitDie": "d8",
                "bab": "中",
                "saves": "强韧高，反射低，意志低",
                "skillPoints": "2 + 智力调整值",
                "description": "这里填写生命骰、BAB、豁免、职业技能、职业能力等参考内容。",
            },
        ],
    }
