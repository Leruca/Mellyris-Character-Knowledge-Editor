import json
import random
import tkinter as tk
from tkinter import messagebox, ttk

from app.constants import CORE_CHARACTER_KEYS
from app.dnd3r import (
    build_dnd_class_calculation,
    build_dnd_preview,
    build_dnd_stat_preview,
    calculate_bab,
    dnd_final_stats,
    dnd_stat_labels,
    parse_class_line,
    parse_int,
    parse_race_adjustments,
    roll_character_hp,
)


class CharacterUIMixin:
    def create_character_tab(self):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text="角色")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=1)

        search_frame = ttk.Frame(tab)
        search_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        search_frame.columnconfigure(1, weight=1)
        ttk.Label(search_frame, text="搜索").grid(row=0, column=0, padx=(0, 6))
        self.character_search_var = tk.StringVar()
        self.character_search_var.trace_add("write", lambda *_: self.refresh_characters())
        ttk.Entry(search_frame, textvariable=self.character_search_var).grid(row=0, column=1, sticky="ew")

        left = ttk.Frame(tab)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.character_tree = ttk.Treeview(left, show="tree")
        self.character_tree.grid(row=0, column=0, sticky="nsew")
        self.configure_tree_tags(self.character_tree)
        self.character_tree.bind("<<TreeviewSelect>>", self.on_character_select)
        self.bind_tree_tools(self.character_tree, "character")
        char_scroll = ttk.Scrollbar(left, orient="vertical", command=self.character_tree.yview)
        char_scroll.grid(row=0, column=1, sticky="ns")
        self.character_tree.configure(yscrollcommand=char_scroll.set)

        buttons = ttk.Frame(left)
        buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(buttons, text="新增角色", command=self.new_character).pack(side="left", padx=2)
        ttk.Button(buttons, text="删除角色", command=self.delete_character).pack(side="left", padx=2)

        form_area = ttk.PanedWindow(tab, orient="horizontal")
        form_area.grid(row=1, column=1, sticky="nsew")

        form_outer = ttk.Frame(form_area)
        form_area.add(form_outer, weight=3)
        form_outer.columnconfigure(0, weight=1)
        form_outer.rowconfigure(0, weight=1)

        self.character_dnd_show_button = ttk.Button(form_outer, text="显示 DND 面板", command=self.toggle_character_dnd_panel)
        self.character_dnd_show_button.place_forget()

        canvas = tk.Canvas(form_outer, highlightthickness=0)
        canvas.grid(row=0, column=0, sticky="nsew")
        form_scroll = ttk.Scrollbar(form_outer, orient="vertical", command=canvas.yview)
        form_scroll.grid(row=0, column=1, sticky="ns")
        canvas.configure(yscrollcommand=form_scroll.set)

        form = ttk.Frame(canvas)
        form_window = canvas.create_window((0, 0), window=form, anchor="nw")

        def update_scroll_region(_event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))

        def update_form_width(event):
            canvas.itemconfigure(form_window, width=event.width)

        def scroll_outer(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        def scroll_inner(event, widget):
            widget.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        form.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", update_form_width)
        canvas.bind("<MouseWheel>", scroll_outer)
        form.bind("<MouseWheel>", scroll_outer)
        form.columnconfigure(1, weight=1)

        self.character_vars = {
            "id": tk.StringVar(),
            "name": tk.StringVar(),
            "category": tk.StringVar(),
            "level": tk.StringVar(value="1"),
            "location": tk.StringVar(),
            "age": tk.StringVar(),
            "gender": tk.StringVar(),
            "species": tk.StringVar(),
        }
        labels = [
            ("ID", "id"),
            ("名称", "name"),
            ("分类路径", "category"),
            ("重要程度 1-5", "level"),
            ("所在位置", "location"),
            ("年龄", "age"),
            ("性别", "gender"),
            ("种族", "species"),
        ]
        self.character_widgets = {}
        for row, (label, key) in enumerate(labels):
            label_widget = ttk.Label(form, text=label)
            label_widget.grid(row=row, column=0, sticky="w", pady=2)
            label_widget.bind("<MouseWheel>", scroll_outer)
            widget = ttk.Entry(form, textvariable=self.character_vars[key])
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            widget.bind("<MouseWheel>", scroll_outer)
            self.character_widgets[key] = widget
        self.bind_category_autocomplete(self.character_widgets["category"])
        self.bind_reference_entry(self.character_widgets["location"], lambda: [x["id"] for x in self.data.get("maps", [])])
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择所在位置",
                self.character_vars["location"],
                kinds={"maps"},
                multi=False,
            ),
        ).grid(row=4, column=2, sticky="w", padx=(4, 0), pady=2)

        current_row = len(labels)
        species_separator = ttk.Separator(form, orient="horizontal")
        species_separator.grid(row=current_row, column=0, columnspan=2, sticky="ew", pady=(8, 6))
        species_separator.bind("<MouseWheel>", scroll_outer)
        current_row += 1

        text_specs = [
            ("外貌：身体补充", "character_body"),
            ("外貌：服装", "character_clothing"),
            ("性格描述", "character_personality"),
            ("个人经历", "character_history"),
            ("说话风格", "character_speech"),
            ("知道的知识 ID，每行一个", "character_knows"),
            ("不知道的知识 ID，每行一个", "character_unknown"),
            ("误解，每行一个", "character_misunderstandings"),
            ("扩展 JSON（自由字段）", "character_extra_json"),
        ]
        self.character_texts = {}
        for label, name in text_specs:
            if name == "character_knows":
                knowledge_separator = ttk.Separator(form, orient="horizontal")
                knowledge_separator.grid(row=current_row, column=0, columnspan=2, sticky="ew", pady=(8, 6))
                knowledge_separator.bind("<MouseWheel>", scroll_outer)
                current_row += 1
                select_frame = ttk.Frame(form)
                select_frame.grid(row=current_row, column=1, sticky="ew", pady=(0, 4))
                select_frame.bind("<MouseWheel>", scroll_outer)
                ttk.Button(
                    select_frame,
                    text="选择角色知识",
                    command=self.open_knowledge_selector,
                ).pack(side="left")
                current_row += 1
            label_widget = ttk.Label(form, text=label)
            label_widget.grid(row=current_row, column=0, sticky="nw", pady=2)
            label_widget.bind("<MouseWheel>", scroll_outer)
            text_frame = ttk.Frame(form)
            text_frame.grid(row=current_row, column=1, sticky="ew", pady=2)
            text_frame.bind("<MouseWheel>", scroll_outer)
            text_frame.columnconfigure(0, weight=1)
            height = 7 if name == "character_extra_json" else 4
            text = tk.Text(text_frame, wrap="word", height=height)
            text.grid(row=0, column=0, sticky="ew")
            text_scroll = ttk.Scrollbar(text_frame, orient="vertical", command=text.yview)
            text_scroll.grid(row=0, column=1, sticky="ns")
            text.configure(yscrollcommand=text_scroll.set)
            text.bind("<MouseWheel>", lambda event, w=text: scroll_inner(event, w))
            self.character_texts[name] = text
            if name in {"character_knows", "character_unknown"}:
                self.bind_reference_text(text)
            current_row += 1

        ttk.Button(form, text="保存角色", command=self.save_character_form).grid(row=current_row, column=1, sticky="e", pady=(8, 12))
        self.create_character_dnd_panel(form_area)
        self.toggle_character_dnd_panel()

    def create_character_dnd_panel(self, parent):
        self.character_dnd_pane = parent
        panel = ttk.LabelFrame(parent, text="DND面板")
        self.character_dnd_panel = panel
        parent.add(panel, weight=2)
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(1, weight=1)
        self.character_dnd_collapsed = tk.BooleanVar(value=False)
        self.character_dnd_texts = {}
        self.character_dnd_stat_vars = {}
        self.character_dnd_wealth_vars = {}
        self.character_dnd_hp_var = tk.StringVar(value="0")

        self.character_dnd_toggle_button = ttk.Button(panel, text="隐藏 DND 面板", command=self.toggle_character_dnd_panel)
        self.character_dnd_toggle_button.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        dnd_scroll_frame = ttk.Frame(panel)
        dnd_scroll_frame.grid(row=1, column=0, sticky="nsew")
        dnd_scroll_frame.columnconfigure(0, weight=1)
        dnd_scroll_frame.rowconfigure(0, weight=1)
        dnd_canvas = tk.Canvas(dnd_scroll_frame, highlightthickness=0)
        dnd_canvas.grid(row=0, column=0, sticky="nsew")
        dnd_scroll = ttk.Scrollbar(dnd_scroll_frame, orient="vertical", command=dnd_canvas.yview)
        dnd_scroll.grid(row=0, column=1, sticky="ns")
        dnd_canvas.configure(yscrollcommand=dnd_scroll.set)
        self.character_dnd_body = ttk.Frame(dnd_canvas)
        dnd_window = dnd_canvas.create_window((0, 0), window=self.character_dnd_body, anchor="nw")

        def update_dnd_scrollregion(_event=None):
            dnd_canvas.configure(scrollregion=dnd_canvas.bbox("all"))

        def update_dnd_width(event):
            dnd_canvas.itemconfigure(dnd_window, width=event.width)

        def scroll_dnd(event):
            dnd_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
            return "break"

        def bind_dnd_mousewheel(widget):
            widget.bind("<MouseWheel>", scroll_dnd, add="+")
            for child in widget.winfo_children():
                if isinstance(child, tk.Text):
                    continue
                bind_dnd_mousewheel(child)

        self.character_dnd_body.bind("<Configure>", update_dnd_scrollregion)
        dnd_canvas.bind("<Configure>", update_dnd_width)
        dnd_canvas.bind("<MouseWheel>", scroll_dnd, add="+")
        dnd_scroll_frame.bind("<MouseWheel>", scroll_dnd, add="+")
        panel.bind("<MouseWheel>", scroll_dnd, add="+")
        self.character_dnd_body.columnconfigure(0, weight=1)
        self.character_dnd_body.rowconfigure(13, weight=1)

        stats_frame = ttk.LabelFrame(self.character_dnd_body, text="基础属性")
        stats_frame.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        for index, key in enumerate(["str", "dex", "con", "int", "wis", "cha"]):
            label = {"str": "力量", "dex": "敏捷", "con": "体质", "int": "智力", "wis": "感知", "cha": "魅力"}[key]
            ttk.Label(stats_frame, text=label).grid(row=index // 3 * 2, column=index % 3, sticky="w", padx=2)
            var = tk.StringVar(value="10")
            ttk.Entry(stats_frame, textvariable=var, width=6).grid(row=index // 3 * 2 + 1, column=index % 3, sticky="ew", padx=2, pady=(0, 4))
            self.character_dnd_stat_vars[key] = var
        ttk.Button(stats_frame, text="随机生成属性", command=self.randomize_character_stats).grid(row=4, column=0, columnspan=3, sticky="ew", pady=(4, 0))

        hp_frame = ttk.Frame(stats_frame)
        hp_frame.grid(row=5, column=0, columnspan=3, sticky="ew", pady=(4, 0))
        hp_frame.columnconfigure(1, weight=1)
        ttk.Label(hp_frame, text="HP").grid(row=0, column=0, sticky="w", padx=(0, 4))
        ttk.Entry(hp_frame, textvariable=self.character_dnd_hp_var, width=8).grid(row=0, column=1, sticky="ew", padx=(0, 4))
        ttk.Button(hp_frame, text="随机生成 HP", command=self.randomize_character_hp).grid(row=0, column=2, sticky="e")

        ttk.Label(self.character_dnd_body, text="种族引用 ID").grid(row=1, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_race_var = tk.StringVar()
        race_frame = ttk.Frame(self.character_dnd_body)
        race_frame.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        race_frame.columnconfigure(0, weight=1)
        race_entry = ttk.Entry(race_frame, textvariable=self.character_dnd_race_var)
        race_entry.grid(row=0, column=0, sticky="ew")
        ttk.Button(
            race_frame,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择种族",
                self.character_dnd_race_var,
                kinds={"rules"},
                rule_types={"races"},
                multi=False,
            ),
        ).grid(row=0, column=1, sticky="w", padx=(4, 0))
        self.bind_reference_entry(race_entry)

        ttk.Label(self.character_dnd_body, text="职业引用 ID + 等级（每行一个，例如 rule.class.fighter 3）").grid(row=3, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["classes"] = self.create_small_text(self.character_dnd_body, 4, 3)
        ttk.Button(
            self.character_dnd_body,
            text="选择职业",
            command=lambda: self.select_text_references(
                "选择职业",
                self.character_dnd_texts["classes"],
                kinds={"rules"},
                rule_types={"classes"},
                line_formatter=lambda item_id, existing=None, value="1": f"{item_id} {value}",
                per_item_label="等级",
                default_value="1",
            ),
        ).grid(row=4, column=1, sticky="nw", padx=(4, 0))
        ttk.Label(self.character_dnd_body, text="专长引用 ID（每行一个）").grid(row=5, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["feats"] = self.create_small_text(self.character_dnd_body, 6, 4)
        ttk.Button(
            self.character_dnd_body,
            text="选择专长",
            command=lambda: self.select_text_references(
                "选择专长",
                self.character_dnd_texts["feats"],
                kinds={"rules"},
                rule_types={"feats"},
            ),
        ).grid(row=6, column=1, sticky="nw", padx=(4, 0))
        ttk.Label(self.character_dnd_body, text="魔法引用 ID（每行一个）").grid(row=7, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["spells"] = self.create_small_text(self.character_dnd_body, 8, 4)
        ttk.Button(
            self.character_dnd_body,
            text="选择魔法",
            command=lambda: self.select_text_references(
                "选择魔法",
                self.character_dnd_texts["spells"],
                kinds={"rules"},
                rule_types={"spells"},
            ),
        ).grid(row=8, column=1, sticky="nw", padx=(4, 0))

        wealth_frame = ttk.LabelFrame(self.character_dnd_body, text="财产")
        wealth_frame.grid(row=9, column=0, sticky="ew", pady=(8, 6))
        wealth_frame.columnconfigure(0, weight=1)
        wealth_fields, self.character_dnd_wealth_vars = self.create_money_fields(wealth_frame, rows=3)
        wealth_fields.grid(row=0, column=0, sticky="ew")

        ttk.Label(self.character_dnd_body, text="物品引用 ID（每行一个）").grid(row=10, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["items"] = self.create_small_text(self.character_dnd_body, 11, 4)
        ttk.Button(
            self.character_dnd_body,
            text="选择物品",
            command=lambda: self.select_text_references(
                "选择物品",
                self.character_dnd_texts["items"],
                kinds={"rules"},
                rule_types={"items"},
                line_formatter=lambda item_id, existing=None, value="1": f"{item_id} {value}",
                per_item_label="数量",
                default_value="1",
            ),
        ).grid(row=11, column=1, sticky="nw", padx=(4, 0))

        ttk.Label(self.character_dnd_body, text="技能引用 ID + 级数（每行一个）").grid(row=12, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["skills"] = self.create_small_text(self.character_dnd_body, 13, 4)
        ttk.Button(
            self.character_dnd_body,
            text="选择技能",
            command=lambda: self.select_text_references(
                "选择技能",
                self.character_dnd_texts["skills"],
                kinds={"rules"},
                rule_types={"skills"},
                line_formatter=lambda item_id, existing=None, value="1": f"{item_id} {value}",
                per_item_label="级数",
                default_value="1",
            ),
        ).grid(row=13, column=1, sticky="nw", padx=(4, 0))

        self.character_dnd_preview = tk.Text(self.character_dnd_body, wrap="word", height=8)
        self.character_dnd_preview.grid(row=14, column=0, sticky="nsew", pady=(8, 4))
        buttons = ttk.Frame(self.character_dnd_body)
        buttons.grid(row=15, column=0, sticky="ew")
        ttk.Button(buttons, text="刷新引用预览", command=self.refresh_character_dnd_preview).pack(side="left", padx=2)
        bind_dnd_mousewheel(self.character_dnd_body)

    def toggle_character_dnd_panel(self):
        if self.character_dnd_collapsed.get():
            if self.character_dnd_pane and self.character_dnd_panel:
                self.character_dnd_pane.add(self.character_dnd_panel, weight=2)
            if hasattr(self, "character_dnd_show_button"):
                self.character_dnd_show_button.place_forget()
            self.character_dnd_toggle_button.configure(text="隐藏 DND 面板")
            self.character_dnd_collapsed.set(False)
        else:
            if self.character_dnd_pane and self.character_dnd_panel:
                self.character_dnd_pane.forget(self.character_dnd_panel)
            if hasattr(self, "character_dnd_show_button"):
                self.character_dnd_show_button.place(relx=1.0, x=-28, y=4, anchor="ne")
                self.character_dnd_show_button.lift()
            self.character_dnd_collapsed.set(True)

    def randomize_character_stats(self):
        for key, var in self.character_dnd_stat_vars.items():
            rolls = sorted([random.randint(1, 6) for _ in range(4)])
            var.set(str(sum(rolls[1:])))
        self.refresh_character_dnd_preview()

    def randomize_character_hp(self):
        data = self.read_character_dnd_panel()
        result = roll_character_hp(data, self.get_rule, random.randint)
        self.character_dnd_hp_var.set(str(result["hp"]))
        self.refresh_character_dnd_preview()

    def load_character_dnd_panel(self, ch):
        if not hasattr(self, "character_dnd_texts"):
            return
        data = ch.get("dnd3r", self.empty_3r_data())
        stats = data.get("stats", {})
        for key, var in self.character_dnd_stat_vars.items():
            var.set(str(stats.get(key, "10")))
        self.character_dnd_hp_var.set(str(data.get("hp", 0) or 0))
        self.set_money_fields(self.character_dnd_wealth_vars, data.get("wealth", 0))
        self.character_dnd_race_var.set(data.get("race", ""))
        for key, text in self.character_dnd_texts.items():
            text.delete("1.0", "end")
            value = data.get(key, [])
            if isinstance(value, str):
                lines = [value]
            else:
                lines = [str(x) for x in value]
            text.insert("1.0", "\n".join(lines))
        self.refresh_character_dnd_preview()

    def read_character_dnd_panel(self):
        if not hasattr(self, "character_dnd_texts"):
            return self.empty_3r_data()
        data = {
            "stats": {key: self.parse_int(var.get(), 10) for key, var in self.character_dnd_stat_vars.items()},
            "hp": self.parse_int(self.character_dnd_hp_var.get(), 0),
            "wealth": self.read_money_fields(self.character_dnd_wealth_vars),
            "race": self.character_dnd_race_var.get().strip(),
        }
        for key, text in self.character_dnd_texts.items():
            data[key] = [x.strip() for x in text.get("1.0", "end").splitlines() if x.strip()]
        return data

    def parse_int(self, value, default=0):
        return parse_int(value, default)

    def parse_class_line(self, line):
        return parse_class_line(line)

    def dnd_stat_labels(self):
        return dnd_stat_labels()

    def parse_race_adjustments(self, race_rule):
        return parse_race_adjustments(race_rule)

    def dnd_final_stats(self, data):
        return dnd_final_stats(data, self.get_rule)

    def refresh_character_dnd_preview(self):
        if not hasattr(self, "character_dnd_preview"):
            return
        data = self.read_character_dnd_panel()
        lines = build_dnd_preview(data, self.get_rule)
        self.character_dnd_preview.delete("1.0", "end")
        self.character_dnd_preview.insert("1.0", "\n".join(lines))

    def build_dnd_stat_preview(self, data):
        return build_dnd_stat_preview(data, self.get_rule)

    def build_dnd_class_calculation(self, data):
        return build_dnd_class_calculation(data, self.get_rule, random.randint)

    def calculate_bab(self, bab_type, level):
        return calculate_bab(bab_type, level)

    def refresh_characters(self):
        self.refresh_tree(self.character_tree, self.data.get("characters", []), self.character_search_var.get())

    def on_character_select(self, _event=None):
        selected = self.character_tree.selection()
        if not selected:
            return
        ch = self.get_character(selected[0])
        if ch:
            if not self.ensure_character_selection_can_change(ch["id"]):
                return
            self.selected_character_id = ch["id"]
            self.load_character_form(ch)

    def load_character_form(self, ch):
        self.character_vars["id"].set(ch.get("id", ""))
        self.character_vars["name"].set(ch.get("name", ""))
        self.character_vars["category"].set(ch.get("category", ""))
        self.character_vars["level"].set(str(ch.get("level", 1)))
        self.character_vars["location"].set(ch.get("location", ""))
        self.character_vars["age"].set(ch.get("age", ""))
        self.character_vars["gender"].set(ch.get("gender", ""))
        self.character_vars["species"].set(ch.get("species", ""))
        legacy_description = ch.get("description", "")
        personality = ch.get("personalityDescription", "")
        if legacy_description and not personality:
            personality = legacy_description
        self.set_text("character_body", ch.get("bodyDescription", ""))
        self.set_text("character_clothing", ch.get("clothingDescription", ""))
        self.set_text("character_personality", personality)
        self.set_text("character_history", ch.get("personalHistory", ""))
        self.set_text("character_speech", ch.get("speechStyle", ""))
        self.set_text("character_knows", "\n".join(ch.get("knows", [])))
        self.set_text("character_unknown", "\n".join(ch.get("unknown", [])))
        self.set_text("character_misunderstandings", "\n".join(ch.get("misunderstandings", [])))
        self.load_character_dnd_panel(ch)
        extra = {k: v for k, v in ch.items() if k not in CORE_CHARACTER_KEYS}
        self.set_text("character_extra_json", json.dumps(extra, ensure_ascii=False, indent=2) if extra else "{}")

    def create_character(self, category="未分类", name="新角色"):
        base = "character.new_character"
        character_id = base
        i = 1
        while self.get_character(character_id):
            i += 1
            character_id = f"{base}_{i}"
        ch = {
            "id": character_id,
            "name": name,
            "category": category or "未分类",
            "level": 1,
            "location": "",
            "age": "",
            "gender": "",
            "species": "",
            "bodyDescription": "",
            "clothingDescription": "",
            "personalityDescription": "",
            "personalHistory": "",
            "speechStyle": "",
            "knows": [],
            "unknown": [],
            "misunderstandings": [],
            "dnd3r": self.empty_3r_data(),
        }
        self.data.setdefault("characters", []).append(ch)
        self.selected_character_id = character_id
        self.refresh_characters()
        self.refresh_output_combo()
        self.character_tree.selection_set(character_id)
        self.load_character_form(ch)
        self.save_data()

    def new_character(self):
        self.create_character()

    def sync_character_form(self, show_errors=True):
        character_id = self.character_vars["id"].get().strip()
        if not character_id:
            if show_errors:
                messagebox.showerror("错误", "ID 不能为空")
            return None
        existing = self.get_character(character_id)
        if existing is None and self.selected_character_id and self.selected_character_id != character_id:
            existing = self.get_character(self.selected_character_id)
        if existing is None:
            existing = {}
            self.data.setdefault("characters", []).append(existing)
        try:
            level = int(self.character_vars["level"].get().strip() or "1")
        except ValueError:
            if show_errors:
                messagebox.showerror("错误", "角色重要程度建议填写数字")
            return None
        try:
            extra = json.loads(self.character_texts["character_extra_json"].get("1.0", "end").strip() or "{}")
        except json.JSONDecodeError as exc:
            if show_errors:
                messagebox.showerror("错误", f"扩展 JSON 格式错误：\n{exc}")
            return None
        if not isinstance(extra, dict):
            if show_errors:
                messagebox.showerror("错误", "扩展 JSON 必须是一个对象，例如 {\"字段\": \"值\"}")
            return None
        for key in CORE_CHARACTER_KEYS:
            extra.pop(key, None)
        existing.pop("parent", None)
        old_location = existing.get("location", "")
        existing.update(
            {
                "id": character_id,
                "name": self.character_vars["name"].get().strip() or character_id,
                "category": self.character_vars["category"].get().strip() or "未分类",
                "level": level,
                "location": self.character_vars["location"].get().strip(),
                "age": self.character_vars["age"].get().strip(),
                "gender": self.character_vars["gender"].get().strip(),
                "species": self.character_vars["species"].get().strip(),
                "bodyDescription": self.character_texts["character_body"].get("1.0", "end").strip(),
                "clothingDescription": self.character_texts["character_clothing"].get("1.0", "end").strip(),
                "personalityDescription": self.character_texts["character_personality"].get("1.0", "end").strip(),
                "personalHistory": self.character_texts["character_history"].get("1.0", "end").strip(),
                "speechStyle": self.character_texts["character_speech"].get("1.0", "end").strip(),
                "knows": self.lines("character_knows"),
                "unknown": self.lines("character_unknown"),
                "misunderstandings": self.lines("character_misunderstandings"),
                "dnd3r": self.read_character_dnd_panel(),
            }
        )
        self.sync_character_location_link(character_id, old_location, existing.get("location", ""))
        existing.update(extra)
        self.selected_character_id = character_id
        return character_id

    def save_character_form(self):
        character_id = self.sync_character_form()
        if not character_id:
            return
        if not self.validate_before_save():
            return
        self.save_data()
        self.refresh_characters()
        self.refresh_output_combo()
        self.show_save_success(character_id)

    def delete_character(self):
        if not self.selected_character_id:
            return
        if not messagebox.askyesno("确认删除", f"删除角色 {self.selected_character_id}？"):
            return
        self.push_undo_state()
        self.data["characters"] = [x for x in self.data.get("characters", []) if x["id"] != self.selected_character_id]
        self.selected_character_id = None
        self.save_data()
        self.refresh_characters()
        self.refresh_output_combo()

    def lines(self, text_name):
        return [x.strip() for x in self.character_texts[text_name].get("1.0", "end").splitlines() if x.strip()]
