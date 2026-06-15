# -*- coding: utf-8 -*-
import random
import re

from app.dnd3r import build_character_sheet_model


TEST_RULES = [
    {
        "id": "rule.race.test_human",
        "type": "races",
        "name": "测试人类",
        "rules": {
            "race": {
                "abilityAdjustments": {"str": 0, "dex": 0, "con": 0, "int": 0, "wis": 0, "cha": 0},
                "size": "medium",
                "speedFt": 30,
                "languages": ["通用语"],
            }
        },
    },
    {
        "id": "rule.class.test_fighter",
        "type": "classes",
        "name": "测试战士",
        "rules": {
            "class": {
                "hitDie": "d10",
                "bab": "high",
                "saves": {"fort": "good", "ref": "poor", "will": "poor"},
                "skillPointsPerLevel": 2,
                "classSkills": [],
            }
        },
    },
    {
        "id": "rule.item.test_sword",
        "type": "items",
        "name": "测试长剑",
        "rules": {
            "item": {
                "kind": "weapon",
                "priceCopper": 1500,
                "weightLb": 4,
                "weapon": {"damage": "1d8", "critical": "19-20/x2", "attackAbility": "str", "enhancement": 0},
            }
        },
    },
    {
        "id": "rule.item.test_axe",
        "type": "items",
        "name": "测试战斧",
        "rules": {
            "item": {
                "kind": "weapon",
                "priceCopper": 1000,
                "weightLb": 6,
                "weapon": {"damage": "1d10", "critical": "x3", "attackAbility": "str", "enhancement": 0},
            }
        },
    },
    {
        "id": "rule.item.test_chain",
        "type": "items",
        "name": "测试链甲衫",
        "rules": {
            "item": {
                "kind": "armor",
                "priceCopper": 10000,
                "weightLb": 25,
                "armor": {"armorBonus": 4, "shieldBonus": 0, "maxDex": 4, "checkPenalty": -2},
            }
        },
    },
]


TEST_CHARACTERS = [
    {
        "id": "combat.test.aria",
        "name": "测试角色A",
        "category": "测试/斗蛐蛐",
        "dnd3r": {
            "race": "rule.race.test_human",
            "classes": ["rule.class.test_fighter 3"],
            "items": ["rule.item.test_sword 1", "rule.item.test_chain 1"],
            "stats": {"str": 16, "dex": 12, "con": 14, "int": 10, "wis": 10, "cha": 10},
            "hp": 28,
            "wealth": 0,
        },
    },
    {
        "id": "combat.test.borin",
        "name": "测试角色B",
        "category": "测试/斗蛐蛐",
        "dnd3r": {
            "race": "rule.race.test_human",
            "classes": ["rule.class.test_fighter 3"],
            "items": ["rule.item.test_axe 1", "rule.item.test_chain 1"],
            "stats": {"str": 14, "dex": 14, "con": 16, "int": 10, "wis": 10, "cha": 8},
            "hp": 31,
            "wealth": 0,
        },
    },
]


COMBAT_STRATEGIES = {
    "random": "随机",
    "attack_only": "仅攻击",
    "defense_only": "仅防守",
}


def merged_test_rules(rules_data):
    rules = list((rules_data or {}).get("rules", []))
    existing_ids = {rule.get("id") for rule in rules}
    rules.extend(rule for rule in TEST_RULES if rule["id"] not in existing_ids)
    return {"schema": 1, "rules": rules}


def get_rule_from(rules_data):
    by_id = {rule.get("id"): rule for rule in (rules_data or {}).get("rules", []) if rule.get("id")}
    return by_id.get


def combat_character_options(data):
    normal = [character for character in (data or {}).get("characters", []) if character.get("dnd3r")]
    return normal + TEST_CHARACTERS


def find_combat_character(data, character_id):
    for character in combat_character_options(data):
        if character.get("id") == character_id:
            return character
    return None


def build_combatant(character, rules_data, rng=None):
    sheet = build_character_sheet_model(character, get_rule_from(merged_test_rules(rules_data)), randint=(rng or random.Random()).randint)
    return {"sheet": sheet, "hp": sheet["hp"], "initiative": 0, "defending": False}


def simulate_duel(left_character, right_character, rules_data=None, seed="", max_rounds=20, strategy="random"):
    rng = random.Random(str(seed)) if str(seed).strip() else random.Random()
    strategy = strategy if strategy in COMBAT_STRATEGIES else "random"
    left = build_combatant(left_character, rules_data or {}, rng=rng)
    right = build_combatant(right_character, rules_data or {}, rng=rng)
    left["initiative"] = roll_d20(rng) + left["sheet"]["mods"].get("dex", 0)
    right["initiative"] = roll_d20(rng) + right["sheet"]["mods"].get("dex", 0)
    order = [(left, right), (right, left)]
    if right["initiative"] > left["initiative"]:
        order = [(right, left), (left, right)]
    events = [
        {
            "type": "initiative",
            "combatants": [
                {"id": left["sheet"]["id"], "name": left["sheet"]["name"], "initiative": left["initiative"]},
                {"id": right["sheet"]["id"], "name": right["sheet"]["name"], "initiative": right["initiative"]},
            ],
            "order": [attacker["sheet"]["id"] for attacker, _defender in order],
        }
    ]
    log = [
        f"{left['sheet']['name']} HP {left['hp']} AC {left['sheet']['armor']['ac']} 先攻 {left['initiative']}",
        f"{right['sheet']['name']} HP {right['hp']} AC {right['sheet']['armor']['ac']} 先攻 {right['initiative']}",
    ]
    for round_index in range(1, max_rounds + 1):
        log.append(f"第 {round_index} 轮")
        events.append({"type": "round_start", "round": round_index})
        for attacker, defender in order:
            if attacker["hp"] <= 0 or defender["hp"] <= 0:
                continue
            action = choose_action(strategy, rng)
            if action == "defend":
                event = resolve_defend(attacker, round_index)
                events.append(event)
                log.append(format_combat_event(event))
                continue
            event = resolve_attack(attacker, defender, rng, round_index)
            events.append(event)
            log.append(format_combat_event(event))
            if defender["hp"] <= 0:
                events.append(
                    {
                        "type": "defeated",
                        "round": round_index,
                        "character": defender["sheet"]["id"],
                        "characterName": defender["sheet"]["name"],
                    }
                )
                log.append(f"{defender['sheet']['name']} 倒下。")
                return {
                    "winner": attacker["sheet"]["id"],
                    "winnerName": attacker["sheet"]["name"],
                    "rounds": round_index,
                    "combatants": [left, right],
                    "events": events,
                    "log": log,
                }
    alive = [combatant for combatant in [left, right] if combatant["hp"] > 0]
    winner = max(alive, key=lambda item: item["hp"]) if alive else None
    events.append(
        {
            "type": "max_rounds",
            "round": max_rounds,
            "winner": winner["sheet"]["id"] if winner else "",
            "winnerName": winner["sheet"]["name"] if winner else "无",
            "remainingHp": {combatant["sheet"]["id"]: combatant["hp"] for combatant in [left, right]},
        }
    )
    return {
        "winner": winner["sheet"]["id"] if winner else "",
        "winnerName": winner["sheet"]["name"] if winner else "无",
        "rounds": max_rounds,
        "combatants": [left, right],
        "events": events,
        "log": log + ["达到最大轮数，按剩余 HP 判定。"],
    }


def choose_action(strategy, rng):
    if strategy == "attack_only":
        return "attack"
    if strategy == "defense_only":
        return "defend"
    return "defend" if rng.random() < 0.3 else "attack"


def resolve_defend(combatant, round_index=0):
    combatant["defending"] = True
    return {
        "type": "defend",
        "round": round_index,
        "character": combatant["sheet"]["id"],
        "characterName": combatant["sheet"]["name"],
        "acBonus": 4,
    }


def resolve_attack(attacker, defender, rng, round_index=0):
    attack = first_attack(attacker["sheet"])
    attack_roll = roll_d20(rng)
    total_attack = attack_roll + attack["total"]
    defense_bonus = 4 if defender.get("defending") else 0
    target_ac = defender["sheet"]["armor"]["ac"] + defense_bonus
    defender["defending"] = False
    hit = attack_roll == 20 or (attack_roll != 1 and total_attack >= target_ac)
    damage = 0
    if hit:
        damage = roll_damage(attack.get("damage") or "1d3", rng) + attacker["sheet"]["mods"].get("str", 0)
        damage = max(1, damage)
        defender["hp"] = max(0, defender["hp"] - damage)
    return {
        "type": "attack",
        "round": round_index,
        "attacker": attacker["sheet"]["id"],
        "attackerName": attacker["sheet"]["name"],
        "defender": defender["sheet"]["id"],
        "defenderName": defender["sheet"]["name"],
        "weapon": attack.get("name", "攻击"),
        "attackRoll": attack_roll,
        "attackBonus": attack["total"],
        "attackTotal": total_attack,
        "targetAc": target_ac,
        "defenseBonus": defense_bonus,
        "hit": hit,
        "damage": damage,
        "defenderHpAfter": defender["hp"],
    }


def format_combat_event(event):
    if event.get("type") == "defend":
        return f"{event['characterName']} 采取防守，下一次被攻击 AC +{event['acBonus']}。"
    if event.get("type") != "attack":
        return ""
    defense_text = f"（含防守 +{event['defenseBonus']}）" if event.get("defenseBonus") else ""
    if not event["hit"]:
        return (
            f"{event['attackerName']} 攻击 {event['defenderName']}："
            f"d20={event['attackRoll']} +{event['attackBonus']} = {event['attackTotal']}，"
            f"目标 AC {event['targetAc']}{defense_text}，未命中。"
        )
    return (
        f"{event['attackerName']} 攻击 {event['defenderName']}："
        f"d20={event['attackRoll']} +{event['attackBonus']} = {event['attackTotal']}，"
        f"目标 AC {event['targetAc']}{defense_text}，命中，"
        f"造成 {event['damage']} 伤害，{event['defenderName']} HP {event['defenderHpAfter']}。"
    )


def first_attack(sheet):
    if sheet.get("attacks"):
        return sheet["attacks"][0]
    return {"name": "徒手", "total": sheet.get("bab", 0) + sheet.get("mods", {}).get("str", 0), "damage": "1d3"}


def roll_d20(rng):
    return rng.randint(1, 20)


def roll_damage(dice_text, rng):
    match = re.search(r"(\d*)d(\d+)(?:\s*([+-])\s*(\d+))?", str(dice_text or "1d3").lower())
    if not match:
        return 1
    count = int(match.group(1) or 1)
    sides = int(match.group(2))
    modifier = int(match.group(4) or 0)
    if match.group(3) == "-":
        modifier = -modifier
    return sum(rng.randint(1, sides) for _ in range(max(1, count))) + modifier
