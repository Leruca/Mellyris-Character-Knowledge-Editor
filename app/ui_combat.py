# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import messagebox, ttk

from app.combat_simulator import COMBAT_STRATEGIES, build_combatant, combat_character_options, find_combat_character, simulate_duel


class CombatUIMixin:
    def create_combat_tab(self):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text="斗蛐蛐")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(3, weight=1)

        controls = ttk.LabelFrame(tab, text="战斗参数")
        controls.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        for column in range(10):
            controls.columnconfigure(column, weight=1 if column in {1, 3} else 0)

        self.combat_left_var = tk.StringVar()
        self.combat_right_var = tk.StringVar()
        self.combat_seed_var = tk.StringVar(value="test")
        self.combat_rounds_var = tk.StringVar(value="20")
        self.combat_strategy_var = tk.StringVar(value=COMBAT_STRATEGIES["random"])

        ttk.Label(controls, text="角色A").grid(row=0, column=0, sticky="w", padx=4, pady=4)
        self.combat_left_combo = ttk.Combobox(controls, textvariable=self.combat_left_var, state="readonly")
        self.combat_left_combo.grid(row=0, column=1, sticky="ew", padx=4, pady=4)
        ttk.Label(controls, text="角色B").grid(row=0, column=2, sticky="w", padx=4, pady=4)
        self.combat_right_combo = ttk.Combobox(controls, textvariable=self.combat_right_var, state="readonly")
        self.combat_right_combo.grid(row=0, column=3, sticky="ew", padx=4, pady=4)
        ttk.Label(controls, text="种子").grid(row=0, column=4, sticky="w", padx=4, pady=4)
        ttk.Entry(controls, textvariable=self.combat_seed_var, width=12).grid(row=0, column=5, sticky="ew", padx=4, pady=4)
        ttk.Label(controls, text="最大轮数").grid(row=0, column=6, sticky="w", padx=4, pady=4)
        ttk.Entry(controls, textvariable=self.combat_rounds_var, width=8).grid(row=0, column=7, sticky="ew", padx=4, pady=4)
        ttk.Label(controls, text="逻辑").grid(row=0, column=8, sticky="w", padx=4, pady=4)
        self.combat_strategy_combo = ttk.Combobox(
            controls,
            textvariable=self.combat_strategy_var,
            values=list(COMBAT_STRATEGIES.values()),
            state="readonly",
            width=8,
        )
        self.combat_strategy_combo.grid(row=0, column=9, sticky="ew", padx=4, pady=4)
        self.combat_left_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_combat_preview())
        self.combat_right_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_combat_preview())

        button_bar = ttk.Frame(tab)
        button_bar.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        ttk.Button(button_bar, text="刷新角色", command=self.refresh_combat_options).pack(side="left", padx=2)
        ttk.Button(button_bar, text="开始战斗", command=self.run_combat_simulation).pack(side="left", padx=2)

        preview = ttk.Frame(tab)
        preview.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        preview.columnconfigure(0, weight=1)
        preview.columnconfigure(1, weight=1)
        self.combat_left_preview = tk.Text(preview, wrap="word", height=9)
        self.combat_right_preview = tk.Text(preview, wrap="word", height=9)
        self.combat_left_preview.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.combat_right_preview.grid(row=0, column=1, sticky="ew", padx=(4, 0))

        self.combat_log = tk.Text(tab, wrap="word", height=24)
        self.combat_log.grid(row=3, column=0, sticky="nsew")
        log_scroll = ttk.Scrollbar(tab, orient="vertical", command=self.combat_log.yview)
        log_scroll.grid(row=3, column=1, sticky="ns")
        self.combat_log.configure(yscrollcommand=log_scroll.set)
        self.refresh_combat_options()

    def refresh_combat_options(self):
        characters = combat_character_options(self.data)
        labels = [self.combat_character_label(character) for character in characters]
        self.combat_character_lookup = dict(zip(labels, [character.get("id", "") for character in characters]))
        self.combat_left_combo.configure(values=labels)
        self.combat_right_combo.configure(values=labels)
        if labels and self.combat_left_var.get() not in labels:
            self.combat_left_var.set(labels[0])
        if len(labels) > 1 and self.combat_right_var.get() not in labels:
            self.combat_right_var.set(labels[1])
        self.update_combat_preview()

    def combat_character_label(self, character):
        return f"{character.get('name', character.get('id', ''))} ({character.get('id', '')})"

    def update_combat_preview(self):
        if not hasattr(self, "combat_left_preview"):
            return
        self.write_combat_preview(self.combat_left_preview, self.selected_combat_character(self.combat_left_var.get()))
        self.write_combat_preview(self.combat_right_preview, self.selected_combat_character(self.combat_right_var.get()))

    def selected_combat_character(self, label):
        character_id = self.combat_character_lookup.get(label, "")
        return find_combat_character(self.data, character_id) if character_id else None

    def write_combat_preview(self, widget, character):
        widget.delete("1.0", "end")
        if not character:
            widget.insert("1.0", "未选择角色")
            return
        combatant = build_combatant(character, self.rules_data)
        widget.insert("1.0", "\n".join(format_sheet_preview(combatant["sheet"])))

    def run_combat_simulation(self):
        left_id = self.combat_character_lookup.get(self.combat_left_var.get(), "")
        right_id = self.combat_character_lookup.get(self.combat_right_var.get(), "")
        if not left_id or not right_id or left_id == right_id:
            messagebox.showwarning("无法开始", "请选择两个不同角色。")
            return
        try:
            max_rounds = max(1, int(self.combat_rounds_var.get().strip() or "20"))
        except ValueError:
            messagebox.showwarning("参数错误", "最大轮数必须是数字。")
            return
        left = find_combat_character(self.data, left_id)
        right = find_combat_character(self.data, right_id)
        strategy = {label: key for key, label in COMBAT_STRATEGIES.items()}.get(self.combat_strategy_var.get(), "random")
        result = simulate_duel(left, right, self.rules_data, seed=self.combat_seed_var.get(), max_rounds=max_rounds, strategy=strategy)
        self.combat_log.delete("1.0", "end")
        self.combat_log.insert("1.0", "\n".join(result["log"]))
        self.update_combat_preview()
        self.status_var.set(f"斗蛐蛐完成：胜者 {result['winnerName']}，{result['rounds']} 轮")


def format_sheet_preview(sheet):
    attacks = sheet.get("attacks") or []
    attack_text = "无"
    if attacks:
        attack = attacks[0]
        attack_text = f"{attack['name']} +{attack['total']} / {attack.get('damage') or '1d3'}"
    saves = sheet.get("saves", {})
    save_text = "，".join(
        f"{label} {saves.get(key, {}).get('total', 0)}"
        for key, label in [("fort", "强韧"), ("ref", "反射"), ("will", "意志")]
    )
    stats = sheet.get("stats", {})
    stat_text = " ".join(f"{key.upper()} {value}" for key, value in stats.items())
    hp_text = f"HP {sheet.get('hp', 0)}"
    if sheet.get("calculated_hp") and sheet.get("calculated_hp") != sheet.get("hp"):
        hp_text += f"（计算参考 {sheet.get('calculated_hp')}）"
    return [
        f"{sheet.get('name', '')}",
        f"等级 {sheet.get('level', 0)} / 种族 {sheet.get('race', '') or '未填'}",
        f"{hp_text} / AC {sheet.get('armor', {}).get('ac', 10)} / BAB {sheet.get('bab', 0)}",
        f"接触 {sheet.get('armor', {}).get('touch_ac', 10)} / 措手不及 {sheet.get('armor', {}).get('flat_footed_ac', 10)}",
        f"速度 {sheet.get('speed', 30)} 尺",
        f"豁免 {save_text}",
        f"攻击 {attack_text}",
        stat_text,
    ]
