import copy
import json
import os
import random
import re
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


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
            ("speed", "速度", "entry"),
            ("languages", "语言", "entry"),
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
            ("skillPoints", "技能点", "entry"),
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
            ("weight", "重量", "entry"),
            ("slot", "装备部位", "entry"),
            ("description", "描述", "text"),
        ],
    },
}
CORE_CHARACTER_KEYS = {
    "id",
    "name",
    "category",
    "level",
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
}


def slugify(text):
    text = text.strip().lower()
    text = re.sub(r"\s+", "_", text)
    text = re.sub(r"[^\w\u4e00-\u9fff.-]+", "", text)
    return text or "item"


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


class HoverPreview:
    def __init__(self, root):
        self.root = root
        self.window = None
        self.current_id = None

    def show(self, x, y, item_id, text):
        if self.current_id == item_id and self.window:
            return
        self.hide()
        self.current_id = item_id
        self.window = tk.Toplevel(self.root)
        self.window.wm_overrideredirect(True)
        self.window.wm_geometry(f"+{x + 16}+{y + 12}")
        label = ttk.Label(
            self.window,
            text=text,
            justify="left",
            padding=8,
            relief="solid",
            borderwidth=1,
            wraplength=420,
        )
        label.pack()

    def hide(self):
        if self.window:
            self.window.destroy()
        self.window = None
        self.current_id = None


class KnowledgeApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x760")
        self.minsize(980, 620)

        self.data_path = DATA_DIR
        self.data = self.load_data(self.data_path)
        self.rules_path = RULES_DIR
        self.rules_data = self.load_rules(self.rules_path)
        self.selected_entry_id = None
        self.selected_character_id = None
        self.selected_map_id = None
        self.character_dnd_pane = None
        self.drag_info = None
        self.drag_target = None
        self.undo_stack = []
        self.redo_stack = []
        self.preview = HoverPreview(self)
        self.status_var = tk.StringVar(value="就绪")

        self.create_widgets()
        self.bind_history_shortcuts()
        self.refresh_all()

    def load_data(self, path):
        if path.exists() and path.is_dir():
            return self.load_data_dir(path)
        if path.exists() and path.is_file():
            with path.open("r", encoding="utf-8-sig") as f:
                return json.load(f)
        if DATA_DIR.exists():
            self.data_path = DATA_DIR
            return self.load_data_dir(DATA_DIR)
        if LEGACY_DATA_FILE.exists():
            with LEGACY_DATA_FILE.open("r", encoding="utf-8-sig") as f:
                data = json.load(f)
            self.data_path = DATA_DIR
            self.save_data(DATA_DIR, data)
            return data
        data = default_data()
        self.save_data(DATA_DIR, data)
        return data

    def load_data_dir(self, path):
        data = {"schema": 1, "entries": [], "characters": [], "maps": []}
        for item_path in sorted((path / ENTRY_DIR_NAME).glob("*.json")):
            data["entries"].append(self.load_json_file(item_path))
        for item_path in sorted((path / CHARACTER_DIR_NAME).glob("*.json")):
            data["characters"].append(self.load_json_file(item_path))
        for item_path in sorted((path / MAP_DIR_NAME).glob("*.json")):
            data["maps"].append(self.load_json_file(item_path))
        if not data["entries"] and not data["characters"] and not data["maps"]:
            data = default_data()
            self.save_data(path, data)
        return data

    def load_json_file(self, path):
        with path.open("r", encoding="utf-8-sig") as f:
            return json.load(f)

    def load_rules(self, path):
        path.mkdir(parents=True, exist_ok=True)
        rules = []
        for folder in RULE_TYPES:
            for item_path in sorted((path / folder).glob("*.json")):
                rules.append(self.load_json_file(item_path))
        if not rules:
            data = default_rules()
            self.save_rules(path, data)
            return data
        return {"schema": 1, "rules": rules}

    def save_rules(self, path=None, data=None, only_changed=False):
        path = path or self.rules_path
        data = data or self.rules_data
        saved = []
        for folder in RULE_TYPES:
            folder_path = path / folder
            folder_path.mkdir(parents=True, exist_ok=True)
            items = [x for x in data.get("rules", []) if x.get("type") == folder]
            saved.extend(self.save_items(folder_path, items, only_changed=only_changed))
        return saved

    def save_data(self, path=None, data=None, only_changed=False):
        path = path or self.data_path
        data = data or self.data
        if path.suffix.lower() == ".json":
            text = json.dumps(data, ensure_ascii=False, indent=2)
            if only_changed and path.exists() and path.read_text(encoding="utf-8-sig") == text:
                return []
            with path.open("w", encoding="utf-8") as f:
                f.write(text)
            return [path]
        return self.save_data_dir(path, data, only_changed=only_changed)

    def save_data_dir(self, path, data, only_changed=False):
        entries_dir = path / ENTRY_DIR_NAME
        characters_dir = path / CHARACTER_DIR_NAME
        maps_dir = path / MAP_DIR_NAME
        entries_dir.mkdir(parents=True, exist_ok=True)
        characters_dir.mkdir(parents=True, exist_ok=True)
        maps_dir.mkdir(parents=True, exist_ok=True)
        saved = []
        saved.extend(self.save_items(entries_dir, data.get("entries", []), only_changed=only_changed))
        saved.extend(self.save_items(characters_dir, data.get("characters", []), only_changed=only_changed))
        saved.extend(self.save_items(maps_dir, data.get("maps", []), only_changed=only_changed))
        return saved

    def save_workspace(self, data_path=None, rules_path=None, only_changed=False):
        saved = []
        saved.extend(self.save_data(data_path or self.data_path, self.data, only_changed=only_changed))
        saved.extend(self.save_rules(rules_path or self.rules_path, self.rules_data, only_changed=only_changed))
        return saved

    def save_items(self, folder, items, only_changed=False):
        expected = set()
        saved = []
        for item in items:
            file_path = folder / f"{self.safe_filename(item['id'])}.json"
            expected.add(file_path.name)
            if folder.name == MAP_DIR_NAME:
                item.pop("category", None)
            text = json.dumps(item, ensure_ascii=False, indent=2)
            if only_changed and file_path.exists() and file_path.read_text(encoding="utf-8-sig") == text:
                continue
            with file_path.open("w", encoding="utf-8") as f:
                f.write(text)
            saved.append(file_path)
        for old_file in folder.glob("*.json"):
            if old_file.name not in expected:
                old_file.unlink()
        return saved

    def safe_filename(self, item_id):
        return re.sub(r'[<>:"/\\|?*]+', "_", item_id)

    def bind_history_shortcuts(self):
        self.bind_all("<Control-z>", self.undo_history)
        self.bind_all("<Control-y>", self.redo_history)

    def history_state(self):
        return {
            "data": copy.deepcopy(self.data),
            "selected_entry_id": self.selected_entry_id,
            "selected_character_id": self.selected_character_id,
            "selected_map_id": getattr(self, "selected_map_id", None),
        }

    def push_undo_state(self):
        self.undo_stack.append(self.history_state())
        self.undo_stack = self.undo_stack[-50:]
        self.redo_stack.clear()

    def clear_history(self):
        self.undo_stack.clear()
        self.redo_stack.clear()

    def saved_target_name(self, item_id=None):
        if item_id:
            return f"{self.safe_filename(item_id)}.json"
        path = Path(self.data_path)
        if path.suffix.lower() == ".json":
            return path.name
        return path.name or str(path)

    def show_save_success(self, item_id=None):
        messagebox.showinfo("保存成功", f"{self.saved_target_name(item_id)} 文件已更新！")

    def show_save_all_success(self, saved_files):
        if not saved_files:
            messagebox.showinfo("全部保存成功", "没有需要保存的文件\n共 0 个文件")
            return
        names = [Path(path).name for path in saved_files]
        shown = names[:10]
        extra_count = max(0, len(names) - len(shown))
        if extra_count:
            shown.append(f"... 省略 {extra_count} 个文件")
        message = "\n".join(shown + [f"共 {len(names)} 个文件"])
        messagebox.showinfo("全部保存成功", message)

    def apply_history_state(self, state):
        self.data = copy.deepcopy(state["data"])
        self.selected_entry_id = state.get("selected_entry_id")
        self.selected_character_id = state.get("selected_character_id")
        self.selected_map_id = state.get("selected_map_id")
        self.save_data()
        self.refresh_all()
        self.restore_history_selection()

    def restore_history_selection(self):
        if self.selected_entry_id and self.get_entry(self.selected_entry_id):
            self.tabs.select(0)
            self.entry_tree.selection_set(self.selected_entry_id)
            self.entry_tree.see(self.selected_entry_id)
            self.load_entry_form(self.get_entry(self.selected_entry_id))
            return
        if self.selected_character_id and self.get_character(self.selected_character_id):
            self.tabs.select(1)
            self.character_tree.selection_set(self.selected_character_id)
            self.character_tree.see(self.selected_character_id)
            self.load_character_form(self.get_character(self.selected_character_id))
            return
        if self.selected_map_id and self.get_map(self.selected_map_id):
            self.tabs.select(2)
            self.map_tree.selection_set(self.selected_map_id)
            self.map_tree.see(self.selected_map_id)
            self.load_map_form(self.get_map(self.selected_map_id))

    def undo_history(self, _event=None):
        if not self.undo_stack:
            self.status_var.set("没有可撤销的移动或删除")
            return "break"
        self.redo_stack.append(self.history_state())
        self.apply_history_state(self.undo_stack.pop())
        self.status_var.set("已撤销上一次移动或删除")
        return "break"

    def redo_history(self, _event=None):
        if not self.redo_stack:
            self.status_var.set("没有可重做的移动或删除")
            return "break"
        self.undo_stack.append(self.history_state())
        self.apply_history_state(self.redo_stack.pop())
        self.status_var.set("已重做上一次移动或删除")
        return "break"

    def create_widgets(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        toolbar = ttk.Frame(self, padding=(8, 6))
        toolbar.grid(row=0, column=0, sticky="ew")
        toolbar.columnconfigure(5, weight=1)

        ttk.Button(toolbar, text="打开文件夹", command=self.open_folder).grid(row=0, column=0, padx=3)
        ttk.Button(toolbar, text="导入旧 JSON", command=self.open_file).grid(row=0, column=1, padx=3)
        ttk.Button(toolbar, text="全部保存", command=self.save_current).grid(row=0, column=2, padx=3)
        ttk.Button(toolbar, text="另存文件夹", command=self.save_as).grid(row=0, column=3, padx=3)
        ttk.Button(toolbar, text="整体校验", command=self.validate_refs).grid(row=0, column=4, padx=3)
        self.path_label = ttk.Label(toolbar, text=str(self.data_path.resolve()))
        self.path_label.grid(row=0, column=5, sticky="e")

        self.tabs = ttk.Notebook(self)
        self.tabs.grid(row=1, column=0, sticky="nsew")
        self.create_entry_tab()
        self.create_character_tab()
        self.create_map_tab()
        self.create_rule_tabs()
        self.create_output_tab()
        ttk.Label(self, textvariable=self.status_var, anchor="w", padding=(8, 4)).grid(row=2, column=0, sticky="ew")

    def create_entry_tab(self):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text="知识条目")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=1)

        search_frame = ttk.Frame(tab)
        search_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        search_frame.columnconfigure(1, weight=1)
        ttk.Label(search_frame, text="搜索").grid(row=0, column=0, padx=(0, 6))
        self.entry_search_var = tk.StringVar()
        self.entry_search_var.trace_add("write", lambda *_: self.refresh_entries())
        ttk.Entry(search_frame, textvariable=self.entry_search_var).grid(row=0, column=1, sticky="ew")

        left = ttk.Frame(tab)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.entry_tree = ttk.Treeview(left, show="tree")
        self.entry_tree.grid(row=0, column=0, sticky="nsew")
        self.configure_tree_tags(self.entry_tree)
        self.entry_tree.bind("<<TreeviewSelect>>", self.on_entry_select)
        self.bind_tree_tools(self.entry_tree, "entry")
        entry_scroll = ttk.Scrollbar(left, orient="vertical", command=self.entry_tree.yview)
        entry_scroll.grid(row=0, column=1, sticky="ns")
        self.entry_tree.configure(yscrollcommand=entry_scroll.set)

        buttons = ttk.Frame(left)
        buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(buttons, text="新增条目", command=self.new_entry).pack(side="left", padx=2)
        ttk.Button(buttons, text="删除条目", command=self.delete_entry).pack(side="left", padx=2)

        form = ttk.Frame(tab)
        form.grid(row=1, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)
        form.rowconfigure(4, weight=1)

        self.entry_vars = {
            "id": tk.StringVar(),
            "title": tk.StringVar(),
            "category": tk.StringVar(),
            "level": tk.StringVar(value="1"),
            "parent": tk.StringVar(),
            "tags": tk.StringVar(),
            "related": tk.StringVar(),
        }
        labels = [
            ("ID", "id"),
            ("标题", "title"),
            ("分类路径", "category"),
            ("父条目 ID", "parent"),
            ("层级", "level"),
            ("标签，逗号分隔", "tags"),
        ]
        self.entry_widgets = {}
        for row, (label, key) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            widget = ttk.Entry(form, textvariable=self.entry_vars[key])
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            self.entry_widgets[key] = widget
        self.bind_category_autocomplete(self.entry_widgets["category"])
        self.bind_reference_entry(self.entry_widgets["parent"])

        ttk.Label(form, text="内容").grid(row=5, column=0, sticky="nw", pady=2)
        self.entry_content = tk.Text(form, wrap="word", height=12)
        self.entry_content.grid(row=5, column=1, sticky="nsew", pady=2)
        ttk.Label(form, text="相关 ID，逗号分隔").grid(row=6, column=0, sticky="w", pady=2)
        related_entry = ttk.Entry(form, textvariable=self.entry_vars["related"])
        related_entry.grid(row=6, column=1, sticky="ew", pady=2)
        self.bind_reference_entry(related_entry)
        ttk.Button(form, text="保存条目", command=self.save_entry_form).grid(row=7, column=1, sticky="e", pady=(8, 0))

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
            "age": tk.StringVar(),
            "gender": tk.StringVar(),
            "species": tk.StringVar(),
        }
        labels = [
            ("ID", "id"),
            ("名称", "name"),
            ("分类路径", "category"),
            ("重要程度 1-5", "level"),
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

    def create_map_tab(self):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text="地图")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=1)

        search_frame = ttk.Frame(tab)
        search_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        search_frame.columnconfigure(1, weight=1)
        ttk.Label(search_frame, text="搜索").grid(row=0, column=0, padx=(0, 6))
        self.map_search_var = tk.StringVar()
        self.map_search_var.trace_add("write", lambda *_: self.refresh_maps())
        ttk.Entry(search_frame, textvariable=self.map_search_var).grid(row=0, column=1, sticky="ew")

        left = ttk.Frame(tab)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.map_tree = ttk.Treeview(left, show="tree")
        self.map_tree.grid(row=0, column=0, sticky="nsew")
        self.configure_tree_tags(self.map_tree)
        self.map_tree.bind("<<TreeviewSelect>>", self.on_map_select)
        self.bind_tree_tools(self.map_tree, "map")
        map_scroll = ttk.Scrollbar(left, orient="vertical", command=self.map_tree.yview)
        map_scroll.grid(row=0, column=1, sticky="ns")
        self.map_tree.configure(yscrollcommand=map_scroll.set)

        buttons = ttk.Frame(left)
        buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(buttons, text="新增地图", command=self.new_map).pack(side="left", padx=2)
        ttk.Button(buttons, text="删除地图", command=self.delete_map).pack(side="left", padx=2)

        form = ttk.Frame(tab)
        form.grid(row=1, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)
        form.rowconfigure(5, weight=1)
        self.map_vars = {
            "id": tk.StringVar(),
            "name": tk.StringVar(),
            "parent": tk.StringVar(),
            "level": tk.StringVar(value="1"),
            "relatedCharacters": tk.StringVar(),
        }
        labels = [
            ("ID", "id"),
            ("名字", "name"),
            ("父地图 ID", "parent"),
            ("层级", "level"),
        ]
        self.map_widgets = {}
        for row, (label, key) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            widget = ttk.Entry(form, textvariable=self.map_vars[key])
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            self.map_widgets[key] = widget
        self.bind_reference_entry(self.map_widgets["parent"], lambda: [x["id"] for x in self.data.get("maps", [])])

        ttk.Label(form, text="描述").grid(row=4, column=0, sticky="nw", pady=2)
        self.map_description = tk.Text(form, wrap="word", height=12)
        self.map_description.grid(row=4, column=1, sticky="nsew", pady=2)
        ttk.Label(form, text="关联角色 ID，逗号分隔").grid(row=5, column=0, sticky="w", pady=2)
        related_entry = ttk.Entry(form, textvariable=self.map_vars["relatedCharacters"])
        related_entry.grid(row=5, column=1, sticky="ew", pady=2)
        self.bind_reference_entry(related_entry)
        ttk.Button(form, text="保存地图", command=self.save_map_form).grid(row=6, column=1, sticky="e", pady=(8, 0))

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

        ttk.Label(self.character_dnd_body, text="种族引用 ID").grid(row=1, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_race_var = tk.StringVar()
        race_entry = ttk.Entry(self.character_dnd_body, textvariable=self.character_dnd_race_var)
        race_entry.grid(row=2, column=0, sticky="ew", pady=(0, 4))
        self.bind_reference_entry(race_entry)

        ttk.Label(self.character_dnd_body, text="职业引用 ID + 等级（每行一个，例如 rule.class.fighter 3）").grid(row=3, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["classes"] = self.create_small_text(self.character_dnd_body, 4, 3)
        ttk.Label(self.character_dnd_body, text="专长引用 ID（每行一个）").grid(row=5, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["feats"] = self.create_small_text(self.character_dnd_body, 6, 4)
        ttk.Label(self.character_dnd_body, text="魔法引用 ID（每行一个）").grid(row=7, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["spells"] = self.create_small_text(self.character_dnd_body, 8, 4)
        ttk.Label(self.character_dnd_body, text="物品引用 ID（每行一个）").grid(row=9, column=0, sticky="w", pady=(4, 1))
        self.character_dnd_texts["items"] = self.create_small_text(self.character_dnd_body, 10, 4)

        self.character_dnd_preview = tk.Text(self.character_dnd_body, wrap="word", height=8)
        self.character_dnd_preview.grid(row=11, column=0, sticky="nsew", pady=(8, 4))
        buttons = ttk.Frame(self.character_dnd_body)
        buttons.grid(row=12, column=0, sticky="ew")
        ttk.Button(buttons, text="刷新引用预览", command=self.refresh_character_dnd_preview).pack(side="left", padx=2)
        bind_dnd_mousewheel(self.character_dnd_body)

    def create_small_text(self, parent, row, height):
        frame = ttk.Frame(parent)
        frame.grid(row=row, column=0, sticky="ew")
        frame.columnconfigure(0, weight=1)
        text = tk.Text(frame, wrap="word", height=height)
        text.grid(row=0, column=0, sticky="ew")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        text.configure(yscrollcommand=scroll.set)
        self.bind_reference_text(text)
        return text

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

    def load_character_dnd_panel(self, ch):
        if not hasattr(self, "character_dnd_texts"):
            return
        data = ch.get("dnd3r", self.empty_3r_data())
        stats = data.get("stats", {})
        for key, var in self.character_dnd_stat_vars.items():
            var.set(str(stats.get(key, "10")))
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
            "race": self.character_dnd_race_var.get().strip(),
        }
        for key, text in self.character_dnd_texts.items():
            data[key] = [x.strip() for x in text.get("1.0", "end").splitlines() if x.strip()]
        return data

    def parse_int(self, value, default=0):
        try:
            return int(str(value).strip())
        except (TypeError, ValueError):
            return default

    def parse_class_line(self, line):
        parts = line.split()
        if not parts:
            return "", 0
        if len(parts) >= 2 and parts[-1].isdigit():
            return " ".join(parts[:-1]), int(parts[-1])
        return parts[0], 1

    def dnd_stat_labels(self):
        return {"str": "力量", "dex": "敏捷", "con": "体质", "int": "智力", "wis": "感知", "cha": "魅力"}

    def parse_race_adjustments(self, race_rule):
        labels = self.dnd_stat_labels()
        by_label = {label: key for key, label in labels.items()}
        adjustments = {key: 0 for key in labels}
        details = []
        unresolved = []
        if not race_rule:
            return adjustments, details, unresolved
        raw = str(race_rule.get("abilityAdjustments", "") or "").strip()
        if not raw or raw == "无":
            return adjustments, details, unresolved
        chunks = [x.strip() for x in re.split(r"[，,；;\n]+", raw) if x.strip()]
        generic_numbers = []
        for chunk in chunks:
            matched = False
            for label, key in by_label.items():
                if label not in chunk:
                    continue
                matched = True
                numbers = re.findall(r"[-+]?\d+", chunk)
                if numbers:
                    value = int(numbers[-1])
                    adjustments[key] += value
                    details.append((label, value, chunk))
                else:
                    unresolved.append(chunk)
                break
            if not matched:
                generic_numbers.extend(int(x) for x in re.findall(r"[-+]?\d+", chunk))
        if not details and generic_numbers:
            unresolved.append(raw)
        return adjustments, details, unresolved

    def dnd_final_stats(self, data):
        base_stats = data.get("stats", {})
        race = self.get_rule(data.get("race", ""))
        adjustments, details, unresolved = self.parse_race_adjustments(race)
        final_stats = {}
        for key in self.dnd_stat_labels():
            final_stats[key] = self.parse_int(base_stats.get(key), 10) + adjustments.get(key, 0)
        return final_stats, adjustments, details, unresolved, race

    def refresh_character_dnd_preview(self):
        if not hasattr(self, "character_dnd_preview"):
            return
        data = self.read_character_dnd_panel()
        lines = ["# DND 引用预览", ""]
        has_content = any(data.get(key) for key in ["race", "classes", "feats", "spells", "items"])
        lines.extend(self.build_dnd_stat_preview(data))
        sections = [("race", "种族"), ("classes", "职业"), ("feats", "专长"), ("spells", "魔法"), ("items", "物品")]
        for key, label in sections:
            values = data.get(key, [])
            if isinstance(values, str):
                values = [values] if values else []
            if not values:
                continue
            lines.append(f"## {label}")
            for value in values:
                rule_id = self.parse_class_line(value)[0] if key == "classes" else value
                rule = self.get_rule(rule_id)
                if rule:
                    if key == "classes":
                        _rid, level = self.parse_class_line(value)
                        lines.append(f"- {rule.get('name', rule_id)} {level}级 ({rule_id})")
                    else:
                        lines.append(f"- {rule.get('name', rule_id)} ({rule_id})")
                else:
                    lines.append(f"- 缺失引用：{value}")
            lines.append("")
        lines.extend(self.build_dnd_class_calculation(data))
        if not has_content:
            lines.append("尚未填写 DND 引用。")
        self.character_dnd_preview.delete("1.0", "end")
        self.character_dnd_preview.insert("1.0", "\n".join(lines))

    def build_dnd_stat_preview(self, data):
        stats = data.get("stats", {})
        labels = self.dnd_stat_labels()
        if not stats:
            return []
        final_stats, adjustments, details, unresolved, race = self.dnd_final_stats(data)
        lines = ["## 基础属性"]
        if race:
            lines.append(f"- 种族：{race.get('name', data.get('race', ''))}")
            if details:
                lines.append("- 种族属性调整：" + "；".join(f"{label} {value:+d}" for label, value, _raw in details))
            if unresolved:
                lines.append("- 未应用的种族属性说明：" + "；".join(unresolved))
        for key, label in labels.items():
            value = self.parse_int(stats.get(key), 10)
            race_adjust = adjustments.get(key, 0)
            final_value = final_stats[key]
            mod = (final_value - 10) // 2
            if race_adjust:
                lines.append(f"- {label} {value} {race_adjust:+d} = {final_value}（调整值 {mod:+d}）")
            else:
                lines.append(f"- {label} {final_value}（调整值 {mod:+d}）")
        lines.append("")
        return lines

    def build_dnd_class_calculation(self, data):
        class_lines = data.get("classes", [])
        if not class_lines:
            return []
        final_stats, _adjustments, _details, _unresolved, _race = self.dnd_final_stats(data)
        con_mod = (self.parse_int(final_stats.get("con"), 10) - 10) // 2
        int_mod = (self.parse_int(final_stats.get("int"), 10) - 10) // 2
        total_bab = 0
        total_skill_points = 0
        hp_parts = []
        lines = ["## 自动计算"]
        for class_line in class_lines:
            rule_id, level = self.parse_class_line(class_line)
            rule = self.get_rule(rule_id)
            if not rule:
                continue
            hit_die = self.parse_int(str(rule.get("hitDie", "")).lower().replace("d", ""), 0)
            bab_type = rule.get("bab", "")
            skill_base = self.parse_int(rule.get("skillPoints", ""), 0)
            hp_rolls = [random.randint(1, hit_die) if hit_die else 0 for _ in range(level)]
            hp_total = sum(hp_rolls) + con_mod * level
            hp_parts.append(f"{rule.get('name', rule_id)}: {' + '.join(str(x) for x in hp_rolls)} + 体质调整{con_mod}x{level} = {hp_total}")
            total_bab += self.calculate_bab(bab_type, level)
            total_skill_points += max(1, skill_base + int_mod) * level
        if hp_parts:
            lines.append("### 生命骰")
            lines.extend(f"- {x}" for x in hp_parts)
        lines.append(f"- BAB 合计：+{total_bab}")
        lines.append(f"- 技能点合计：{total_skill_points}")
        lines.append("")
        return lines

    def calculate_bab(self, bab_type, level):
        if bab_type == "高":
            return level
        if bab_type == "中":
            return level * 3 // 4
        return level // 2

    def create_rule_tabs(self):
        self.rule_trees = {}
        self.rule_forms = {}
        self.selected_rule_ids = {}
        for rule_type, spec in RULE_TYPES.items():
            self.create_rule_tab(rule_type, spec)

    def create_rule_tab(self, rule_type, spec):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text=spec["label"])
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=1)

        top = ttk.Frame(tab)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Button(top, text="新增", command=lambda: self.create_rule(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="保存", command=lambda: self.save_rule_form(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="删除", command=lambda: self.delete_rule(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="打开 rules 文件夹", command=lambda: self.open_rules_folder(rule_type)).pack(side="left", padx=2)

        tree = ttk.Treeview(tab, show="tree")
        tree.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        tree.bind("<<TreeviewSelect>>", lambda _event, t=rule_type: self.on_rule_select(t))
        tree.bind("<Button-3>", lambda event, t=rule_type: self.show_rule_tree_menu(event, t))
        tree.bind("<ButtonPress-1>", lambda event, t=rule_type: self.start_rule_drag(event, t), add="+")
        tree.bind("<B1-Motion>", lambda event, t=rule_type: self.update_rule_drag(event, t), add="+")
        tree.bind("<ButtonRelease-1>", lambda event, t=rule_type: self.finish_rule_drag(event, t), add="+")
        tree.tag_configure("rule_category", foreground="#555555")
        tree.tag_configure("rule_item", foreground="#7A4F00")
        tree.tag_configure("drop_target", background="#D9EAF7")
        self.rule_trees[rule_type] = tree

        form = ttk.Frame(tab)
        form.grid(row=1, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)
        widgets = {}
        ttk.Label(form, text="ID").grid(row=0, column=0, sticky="w", pady=2)
        id_var = tk.StringVar()
        id_entry = ttk.Entry(form, textvariable=id_var)
        id_entry.grid(row=0, column=1, sticky="ew", pady=2)
        widgets["id"] = ("entry", id_var)
        for row, (key, label, kind) in enumerate(spec["fields"], start=1):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="nw", pady=2)
            if kind == "text":
                text = tk.Text(form, wrap="word", height=6)
                text.grid(row=row, column=1, sticky="ew", pady=2)
                widgets[key] = ("text", text)
            else:
                var = tk.StringVar()
                entry = ttk.Entry(form, textvariable=var)
                entry.grid(row=row, column=1, sticky="ew", pady=2)
                widgets[key] = ("entry", var)
        self.rule_forms[rule_type] = widgets
        self.refresh_rule_tree(rule_type)

    def rules_for_type(self, rule_type):
        return [rule for rule in self.rules_data.get("rules", []) if rule.get("type") == rule_type]

    def refresh_rule_tree(self, rule_type):
        tree = self.rule_trees[rule_type]
        open_state = self.capture_tree_open_state(tree)
        tree.delete(*tree.get_children())
        nodes = {}
        for rule in sorted(self.rules_for_type(rule_type), key=lambda x: (x.get("category", ""), x.get("name", ""))):
            parts = [p for p in rule.get("category", "未分类").split("/") if p]
            parent = ""
            path = ""
            for part in parts:
                path = f"{path}/{part}" if path else part
                category_iid = f"rule_category::{rule_type}::{path}"
                if category_iid not in nodes:
                    nodes[category_iid] = tree.insert(
                        parent,
                        "end",
                        iid=category_iid,
                        text=f"▸ {part}",
                        open=True,
                        values=("category", path),
                        tags=("rule_category",),
                    )
                parent = category_iid
            tree.insert(parent, "end", iid=rule["id"], text=rule.get("name", rule["id"]), values=("rule", rule["id"]), tags=("rule_item",))
        self.restore_tree_open_state(tree, open_state)

    def on_rule_select(self, rule_type):
        selected = self.rule_trees[rule_type].selection()
        if not selected:
            return
        rule = self.get_rule(selected[0])
        if rule:
            self.selected_rule_ids[rule_type] = rule["id"]
            self.load_rule_form(rule_type, rule)

    def rule_tree_node_type(self, rule_type, node):
        if not node:
            return "blank"
        if self.get_rule(node):
            return "rule"
        tree = self.rule_trees[rule_type]
        values = tree.item(node, "values") if tree.exists(node) else ()
        if values and values[0] == "category":
            return "category"
        return "blank"

    def rule_tree_category_path(self, rule_type, node):
        if not node:
            return ""
        rule = self.get_rule(node)
        if rule:
            return rule.get("category", "")
        tree = self.rule_trees[rule_type]
        if not tree.exists(node):
            return ""
        values = tree.item(node, "values")
        if values and values[0] == "category":
            return values[1]
        return ""

    def show_rule_tree_menu(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        node = tree.identify_row(event.y)
        if node:
            tree.selection_set(node)
        node_type = self.rule_tree_node_type(rule_type, node)
        menu = tk.Menu(self, tearoff=0)
        if node_type == "category":
            menu.add_command(label="重命名分类", command=lambda: self.rename_rule_category(rule_type, node))
            menu.add_command(label="添加子分类", command=lambda: self.add_child_rule_category(rule_type, node))
            menu.add_command(label="添加同级分类", command=lambda: self.add_sibling_rule_category(rule_type, node))
            menu.add_separator()
            menu.add_command(label="添加条目", command=lambda: self.create_rule(rule_type, category=self.rule_tree_category_path(rule_type, node)))
        elif node_type == "rule":
            menu.add_command(label="重命名条目", command=lambda: self.rename_rule_item(rule_type, node))
            menu.add_command(label="添加同级条目", command=lambda: self.create_rule(rule_type, category=self.rule_tree_category_path(rule_type, node)))
            menu.add_separator()
            menu.add_command(label="删除条目", command=lambda: self.delete_rule(rule_type, rule_id=node))
        else:
            menu.add_command(label="添加顶级分类", command=lambda: self.add_top_rule_category(rule_type))
            menu.add_command(label="添加顶级条目", command=lambda: self.create_rule(rule_type))
        menu.tk_popup(event.x_root, event.y_root)

    def rename_rule_item(self, rule_type, rule_id):
        rule = self.get_rule(rule_id)
        if not rule:
            return
        new_name = self.prompt_text("重命名条目", "新名称", rule.get("name", ""))
        if not new_name:
            return
        rule["name"] = new_name
        self.save_rules()
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(rule_id)
        self.load_rule_form(rule_type, rule)

    def rename_rule_category(self, rule_type, node):
        old_path = self.rule_tree_category_path(rule_type, node)
        old_name = old_path.split("/")[-1] if old_path else ""
        new_name = self.prompt_text("重命名分类", "新分类名", old_name)
        if not old_path or not new_name:
            return
        parent_path = "/".join(old_path.split("/")[:-1])
        new_path = f"{parent_path}/{new_name}" if parent_path else new_name
        self.replace_rule_category_prefix(rule_type, old_path, new_path)

    def add_child_rule_category(self, rule_type, node):
        base = self.rule_tree_category_path(rule_type, node)
        name = self.prompt_text("添加子分类", "分类名", "新分类")
        if name:
            category = f"{base}/{name}" if base else name
            self.create_rule(rule_type, category=category, name=f"{name} 新条目")

    def add_sibling_rule_category(self, rule_type, node):
        base = self.rule_tree_category_path(rule_type, node)
        parent = "/".join(base.split("/")[:-1])
        name = self.prompt_text("添加同级分类", "分类名", "新分类")
        if name:
            category = f"{parent}/{name}" if parent else name
            self.create_rule(rule_type, category=category, name=f"{name} 新条目")

    def add_top_rule_category(self, rule_type):
        name = self.prompt_text("添加顶级分类", "分类名", "新分类")
        if name:
            self.create_rule(rule_type, category=name, name=f"{name} 新条目")

    def replace_rule_category_prefix(self, rule_type, old_path, new_path):
        prefix = old_path + "/"
        changed = False
        for rule in self.rules_for_type(rule_type):
            category = rule.get("category", "")
            if category == old_path:
                rule["category"] = new_path
                changed = True
            elif category.startswith(prefix):
                rule["category"] = new_path + category[len(old_path):]
                changed = True
        if changed:
            self.save_rules()
            self.refresh_rule_tree(rule_type)
            self.status_var.set(f"规则分类已更新：{old_path} -> {new_path}")

    def start_rule_drag(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        node = tree.identify_row(event.y)
        if not node:
            return
        nodes = self.rule_drag_source_nodes(rule_type, node)
        self.drag_info = {"tree": tree, "kind": "rule", "rule_type": rule_type, "node": node, "nodes": nodes}
        if node in tree.selection() and len(tree.selection()) > 1:
            return "break"

    def update_rule_drag(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        if not self.drag_info or self.drag_info.get("tree") is not tree or self.drag_info.get("kind") != "rule":
            return
        target = tree.identify_row(event.y)
        self.set_drag_target(tree, target)

    def finish_rule_drag(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        if not self.drag_info or self.drag_info.get("tree") is not tree or self.drag_info.get("kind") != "rule":
            return
        source = self.drag_info["node"]
        sources = self.normalize_rule_drag_sources(rule_type, self.drag_info.get("nodes", [source]))
        target = tree.identify_row(event.y)
        self.drag_info = None
        self.clear_drag_target(tree)
        if not source or not target or target in sources:
            return
        if not sources:
            return
        self.move_rule_nodes(rule_type, sources, target)

    def rule_drag_source_nodes(self, rule_type, node):
        tree = self.rule_trees[rule_type]
        selected = [x for x in tree.selection() if tree.exists(x)]
        if node in selected:
            return selected
        return [node]

    def normalize_rule_drag_sources(self, rule_type, sources):
        tree = self.rule_trees[rule_type]
        existing = []
        seen = set()
        for node in sources:
            if node and tree.exists(node) and node not in seen:
                existing.append(node)
                seen.add(node)
        category_paths = [
            self.rule_tree_category_path(rule_type, node)
            for node in existing
            if self.rule_tree_node_type(rule_type, node) == "category"
        ]
        normalized = []
        for node in existing:
            node_type = self.rule_tree_node_type(rule_type, node)
            if node_type == "category":
                path = self.rule_tree_category_path(rule_type, node)
                if any(path.startswith(other + "/") for other in category_paths if other and other != path):
                    continue
            elif node_type == "rule":
                rule = self.get_rule(node)
                category = rule.get("category", "") if rule else ""
                if any(category == path or category.startswith(path + "/") for path in category_paths if path):
                    continue
            normalized.append(node)
        return normalized

    def rule_drag_source_label(self, rule_type, nodes):
        nodes = self.normalize_rule_drag_sources(rule_type, nodes)
        if len(nodes) == 1:
            return self.rule_drag_label(rule_type, nodes[0])
        return f"{len(nodes)} 个规则项"

    def rule_drag_label(self, rule_type, node):
        node_type = self.rule_tree_node_type(rule_type, node)
        if node_type == "category":
            return f"分类 {self.rule_tree_category_path(rule_type, node)}"
        rule = self.get_rule(node)
        if rule:
            return f"条目 {rule.get('name', node)}"
        return "空白"

    def rule_drop_category_path(self, rule_type, target):
        node_type = self.rule_tree_node_type(rule_type, target)
        if node_type == "category":
            return self.rule_tree_category_path(rule_type, target)
        rule = self.get_rule(target)
        if rule:
            return rule.get("category", "")
        return ""

    def rule_category_drop_path(self, rule_type, old_path, target):
        target_path = self.rule_drop_category_path(rule_type, target)
        name = old_path.split("/")[-1]
        return f"{target_path}/{name}" if target_path else name

    def move_rule_nodes(self, rule_type, sources, target):
        target_category = self.rule_drop_category_path(rule_type, target)
        category_moves = []
        rule_moves = []
        for source in sources:
            node_type = self.rule_tree_node_type(rule_type, source)
            if node_type == "category":
                old_path = self.rule_tree_category_path(rule_type, source)
                new_path = self.rule_category_drop_path(rule_type, old_path, target)
                if old_path and new_path != old_path and not new_path.startswith(old_path + "/"):
                    category_moves.append((old_path, new_path))
            elif node_type == "rule":
                rule = self.get_rule(source)
                if rule and rule.get("category", "") != target_category:
                    rule_moves.append((rule, target_category))
        if not category_moves and not rule_moves:
            self.status_var.set("规则拖动没有产生变化")
            return
        for old_path, new_path in category_moves:
            prefix = old_path + "/"
            for rule in self.rules_for_type(rule_type):
                category = rule.get("category", "")
                if category == old_path:
                    rule["category"] = new_path
                elif category.startswith(prefix):
                    rule["category"] = new_path + category[len(old_path):]
        for rule, new_category in rule_moves:
            rule["category"] = new_category
        self.save_rules()
        self.refresh_rule_tree(rule_type)
        moved_ids = [rule["id"] for rule, _new_category in rule_moves]
        tree = self.rule_trees[rule_type]
        if moved_ids:
            tree.selection_set(moved_ids)
            tree.see(moved_ids[-1])
        self.status_var.set(f"已移动 {len(category_moves) + len(rule_moves)} 个规则项")

    def get_rule(self, rule_id):
        return next((x for x in self.rules_data.get("rules", []) if x.get("id") == rule_id), None)

    def load_rule_form(self, rule_type, rule):
        for key, (kind, widget) in self.rule_forms[rule_type].items():
            value = rule.get(key, "")
            if kind == "text":
                widget.delete("1.0", "end")
                widget.insert("1.0", value)
            else:
                widget.set(str(value))

    def read_rule_form(self, rule_type):
        data = {"type": rule_type}
        for key, (kind, widget) in self.rule_forms[rule_type].items():
            if kind == "text":
                data[key] = widget.get("1.0", "end").strip()
            else:
                data[key] = widget.get().strip()
        data["id"] = data.get("id") or f"rule.{rule_type}.{slugify(data.get('name', 'new'))}"
        data["name"] = data.get("name") or data["id"]
        data["category"] = data.get("category") or f"3R/{RULE_TYPES[rule_type]['label']}"
        return data

    def create_rule(self, rule_type, category=None, name="新条目"):
        base = f"rule.{rule_type}.new"
        rule_id = base
        i = 1
        while self.get_rule(rule_id):
            i += 1
            rule_id = f"{base}_{i}"
        rule = {"id": rule_id, "type": rule_type, "name": name, "category": category or f"3R/{RULE_TYPES[rule_type]['label']}", "source": ""}
        for key, _label, _kind in RULE_TYPES[rule_type]["fields"]:
            rule.setdefault(key, "")
        self.rules_data.setdefault("rules", []).append(rule)
        self.selected_rule_ids[rule_type] = rule_id
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(rule_id)
        self.load_rule_form(rule_type, rule)
        self.save_rules()

    def save_rule_form(self, rule_type):
        selected_id = self.selected_rule_ids.get(rule_type)
        rule = self.get_rule(selected_id) if selected_id else None
        data = self.read_rule_form(rule_type)
        if rule is None:
            rule = {}
            self.rules_data.setdefault("rules", []).append(rule)
        rule.clear()
        rule.update(data)
        self.selected_rule_ids[rule_type] = rule["id"]
        self.save_rules()
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(rule["id"])
        messagebox.showinfo("保存成功", f"{self.safe_filename(rule['id'])}.json 文件已更新！")

    def delete_rule(self, rule_type, rule_id=None):
        rule_id = rule_id or self.selected_rule_ids.get(rule_type)
        if not rule_id:
            return
        rule = self.get_rule(rule_id)
        if not rule:
            return
        if not messagebox.askyesno("确认删除", f"删除 {rule.get('name', rule_id)}？"):
            return
        self.rules_data["rules"] = [x for x in self.rules_data.get("rules", []) if x.get("id") != rule_id]
        self.selected_rule_ids[rule_type] = None
        self.save_rules()
        self.refresh_rule_tree(rule_type)

    def open_rules_folder(self, rule_type):
        path = self.rules_path / rule_type
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(path)
        except OSError as exc:
            messagebox.showerror("错误", f"无法打开路径：\n{exc}")

    def create_output_tab(self):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text="角色扮演输出")
        tab.columnconfigure(0, weight=3)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=1)

        top = ttk.Frame(tab)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="角色").grid(row=0, column=0, padx=(0, 6))
        self.output_character_var = tk.StringVar()
        self.output_character_combo = ttk.Combobox(top, textvariable=self.output_character_var, state="readonly")
        self.output_character_combo.grid(row=0, column=1, sticky="ew")
        self.output_character_combo.bind("<<ComboboxSelected>>", lambda _event: self.load_3r_panel_for_selected())
        ttk.Button(top, text="生成上下文", command=self.generate_context).grid(row=0, column=2, padx=4)
        ttk.Button(top, text="保存3R栏位", command=self.save_3r_panel).grid(row=0, column=3, padx=4)
        ttk.Button(top, text="复制", command=self.copy_output).grid(row=0, column=4, padx=4)
        ttk.Button(top, text="导出 TXT", command=self.export_output).grid(row=0, column=5, padx=4)

        self.output_text = tk.Text(tab, wrap="word")
        self.output_text.grid(row=1, column=0, sticky="nsew")
        self.create_3r_panel(tab)

    def create_3r_panel(self, parent):
        panel = ttk.LabelFrame(parent, text="3R 任务卡")
        panel.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(9, weight=1)
        self.dnd3r_texts = {}
        specs = [
            ("职业", "classes", 3),
            ("专长", "feats", 4),
            ("魔法", "spells", 5),
            ("物品", "items", 5),
        ]
        row = 0
        for label, key, height in specs:
            ttk.Label(panel, text=f"{label}（每行一个）").grid(row=row, column=0, sticky="w", pady=(4, 1))
            row += 1
            frame = ttk.Frame(panel)
            frame.grid(row=row, column=0, sticky="ew")
            frame.columnconfigure(0, weight=1)
            text = tk.Text(frame, wrap="word", height=height)
            text.grid(row=0, column=0, sticky="ew")
            scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
            scroll.grid(row=0, column=1, sticky="ns")
            text.configure(yscrollcommand=scroll.set)
            self.dnd3r_texts[key] = text
            row += 1
        ttk.Button(panel, text="重新计算任务卡", command=self.refresh_3r_task_card).grid(row=row, column=0, sticky="ew", pady=(8, 4))
        row += 1
        self.dnd3r_task_text = tk.Text(panel, wrap="word", height=10)
        self.dnd3r_task_text.grid(row=row, column=0, sticky="nsew")

    def current_output_character_id(self):
        raw = self.output_character_var.get()
        return raw.split("|", 1)[0].strip() if raw else ""

    def load_3r_panel_for_selected(self):
        if not hasattr(self, "dnd3r_texts"):
            return
        ch = self.get_character(self.current_output_character_id())
        data = ch.get("dnd3r", {}) if ch else {}
        for key, text in self.dnd3r_texts.items():
            text.delete("1.0", "end")
            value = data.get(key, [])
            if isinstance(value, str):
                lines = [value]
            else:
                lines = [str(x) for x in value]
            text.insert("1.0", "\n".join(lines))
        self.refresh_3r_task_card()

    def read_3r_panel(self):
        return {
            key: [x.strip() for x in text.get("1.0", "end").splitlines() if x.strip()]
            for key, text in self.dnd3r_texts.items()
        }

    def empty_3r_data(self):
        return {"race": "", "classes": [], "feats": [], "spells": [], "items": []}

    def save_3r_panel(self):
        ch = self.get_character(self.current_output_character_id())
        if not ch:
            return
        data = ch.get("dnd3r", self.empty_3r_data())
        data.update(self.read_3r_panel())
        ch["dnd3r"] = data
        self.save_data()
        self.refresh_3r_task_card()
        self.show_save_success(ch["id"])

    def refresh_3r_task_card(self):
        if not hasattr(self, "dnd3r_task_text"):
            return
        data = self.read_3r_panel()
        tasks = self.build_3r_tasks(data)
        self.dnd3r_task_text.delete("1.0", "end")
        self.dnd3r_task_text.insert("1.0", "\n".join(tasks))

    def build_3r_tasks(self, data):
        tasks = ["# 3R 自动计算任务卡", ""]
        if data.get("classes"):
            tasks += ["## 职业", *[f"- 确认职业等级与职业能力：{x}" for x in data["classes"]], ""]
        if data.get("feats"):
            tasks += ["## 专长", *[f"- 检查前置条件、加值与适用场景：{x}" for x in data["feats"]], ""]
        if data.get("spells"):
            tasks += ["## 魔法", *[f"- 检查法术等级、豁免、施法时间、持续时间与材料：{x}" for x in data["spells"]], ""]
        if data.get("items"):
            tasks += ["## 物品", *[f"- 检查价格、重量、装备部位、使用次数与规则效果：{x}" for x in data["items"]], ""]
        if len(tasks) == 2:
            tasks.append("尚未填写 3R 列表。")
        return tasks

    def refresh_all(self):
        self.refresh_entries()
        self.refresh_characters()
        self.refresh_maps()
        self.refresh_output_combo()
        self.path_label.configure(text=f"知识库：{self.data_path.resolve()} | rules：{self.rules_path.resolve()}")

    def refresh_tree(self, tree, rows, search, use_categories=True):
        open_state = self.capture_tree_open_state(tree)
        tree.delete(*tree.get_children())
        nodes = {}
        search = search.strip().lower()
        visible = []
        for row in rows:
            text_blob = json.dumps(row, ensure_ascii=False).lower()
            if search and search not in text_blob:
                continue
            visible.append(row)
        row_by_id = {row["id"]: row for row in visible}
        children = {}
        roots = []
        for row in visible:
            parent = row.get("parent", "") if row["id"].startswith(("knowledge.", "map.")) else ""
            if parent and parent in row_by_id:
                children.setdefault(parent, []).append(row)
            else:
                roots.append(row)

        def sort_key(item):
            return (self.effective_level(item, row_by_id), item.get("title", item.get("name", item.get("id"))))

        def insert_row(row, parent_node):
            prefix = "R" if row["id"].startswith("character.") else ("M" if row["id"].startswith("map.") else "L")
            level = int(row.get("level", 1) or 1) if prefix == "R" else self.effective_level(row, row_by_id)
            label = f"◆ {prefix}{level}  {row.get('title', row.get('name', row.get('id')))}"
            tag = "character_item" if row["id"].startswith("character.") else ("map_item" if row["id"].startswith("map.") else "entry_item")
            node = tree.insert(parent_node, "end", iid=row["id"], text=label, values=("item", row["id"]), tags=(tag,))
            for child in sorted(children.get(row["id"], []), key=sort_key):
                insert_row(child, node)

        for row in sorted(roots, key=lambda x: (x.get("category", ""), sort_key(x))):
            parts = [p for p in row.get("category", "未分类").split("/") if p] if use_categories else []
            parent = ""
            path = ""
            for part in parts:
                path = f"{path}/{part}" if path else part
                if path not in nodes:
                    nodes[path] = tree.insert(parent, "end", text=f"▸ {part}", open=True, values=("category", path), tags=("category",))
                parent = nodes[path]
            insert_row(row, parent)
        self.restore_tree_open_state(tree, open_state)

    def capture_tree_open_state(self, tree):
        state = {}

        def walk(node):
            values = tree.item(node, "values")
            if values:
                state[tuple(values)] = bool(tree.item(node, "open"))
            for child in tree.get_children(node):
                walk(child)

        for root in tree.get_children():
            walk(root)
        return state

    def restore_tree_open_state(self, tree, state):
        def walk(node):
            values = tree.item(node, "values")
            key = tuple(values) if values else None
            if key in state:
                tree.item(node, open=state[key])
            for child in tree.get_children(node):
                walk(child)

        for root in tree.get_children():
            walk(root)

    def effective_level(self, row, row_by_id=None, seen=None):
        parent_id = row.get("parent", "")
        if not parent_id:
            return int(row.get("level", 1) or 1)
        row_by_id = row_by_id or {
            x["id"]: x for x in self.data.get("entries", []) + self.data.get("characters", []) + self.data.get("maps", [])
        }
        parent = row_by_id.get(parent_id)
        if not parent:
            return int(row.get("level", 1) or 1)
        seen = seen or set()
        if row["id"] in seen:
            return int(row.get("level", 1) or 1)
        seen.add(row["id"])
        return self.effective_level(parent, row_by_id, seen) + 1

    def display_level(self, row):
        if row["id"].startswith("character."):
            return int(row.get("level", 1) or 1)
        return self.effective_level(row)

    def refresh_entries(self):
        self.refresh_tree(self.entry_tree, self.data.get("entries", []), self.entry_search_var.get())

    def refresh_characters(self):
        self.refresh_tree(self.character_tree, self.data.get("characters", []), self.character_search_var.get())

    def refresh_maps(self):
        self.refresh_tree(self.map_tree, self.data.get("maps", []), self.map_search_var.get(), use_categories=False)

    def refresh_output_combo(self):
        choices = [f"{c['id']} | {c.get('name', '')}" for c in self.data.get("characters", [])]
        self.output_character_combo["values"] = choices
        if choices and not self.output_character_var.get():
            self.output_character_var.set(choices[0])
        self.load_3r_panel_for_selected()

    def configure_tree_tags(self, tree):
        tree.tag_configure("category", foreground="#555555")
        tree.tag_configure("entry_item", foreground="#0B5394")
        tree.tag_configure("character_item", foreground="#7A3E9D")
        tree.tag_configure("map_item", foreground="#38761D")
        tree.tag_configure("drop_target", background="#D9EAF7")

    def bind_tree_tools(self, tree, kind):
        tree.bind("<Button-3>", lambda event, t=tree, k=kind: self.show_tree_menu(event, t, k))
        tree.bind("<ButtonPress-1>", lambda event, t=tree, k=kind: self.start_tree_drag(event, t, k), add="+")
        tree.bind("<B1-Motion>", lambda event, t=tree, k=kind: self.update_tree_drag(event, t, k), add="+")
        tree.bind("<ButtonRelease-1>", lambda event, t=tree, k=kind: self.finish_tree_drag(event, t, k), add="+")

    def show_tree_menu(self, event, tree, kind):
        node = tree.identify_row(event.y)
        if node:
            tree.selection_set(node)
        menu = tk.Menu(self, tearoff=0)
        node_type = self.tree_node_type(tree, node)
        if node_type == "category":
            if kind == "map":
                return
            menu.add_command(label="重命名分类", command=lambda: self.rename_category(tree, node, kind))
            menu.add_command(label="添加子分类", command=lambda: self.add_child_category(tree, node, kind))
            menu.add_command(label="添加同级分类", command=lambda: self.add_sibling_category(tree, node, kind))
            menu.add_separator()
            menu.add_command(label="添加子条目", command=lambda: self.add_item_under_category(tree, node, kind))
        elif node_type == "item":
            menu.add_command(label="重命名条目/角色", command=lambda: self.rename_item(node, kind))
            if kind == "entry":
                menu.add_command(label="添加子条目", command=lambda: self.add_child_item(node, kind))
            menu.add_command(label="添加同级条目/角色", command=lambda: self.add_sibling_item(node, kind))
            menu.add_separator()
            menu.add_command(label="删除条目/角色", command=lambda: self.delete_item_by_id(node, kind))
        else:
            menu.add_command(label="添加顶级条目/角色", command=lambda: self.add_top_item(kind))
            if kind != "map":
                menu.add_command(label="添加顶级分类", command=lambda: self.add_top_category(kind))
        menu.tk_popup(event.x_root, event.y_root)

    def tree_node_type(self, tree, node):
        if not node:
            return "blank"
        if self.lookup_id(node):
            return "item"
        return "category"

    def tree_category_path(self, tree, node):
        if not node:
            return ""
        item = self.lookup_id(node)
        if item:
            return item.get("category", "")
        values = tree.item(node, "values")
        if values and len(values) >= 2 and values[0] == "category":
            return values[1]
        return ""

    def prompt_text(self, title, label, initial=""):
        dialog = tk.Toplevel(self)
        dialog.title(title)
        dialog.transient(self)
        dialog.grab_set()
        dialog.columnconfigure(1, weight=1)
        ttk.Label(dialog, text=label).grid(row=0, column=0, padx=8, pady=8, sticky="w")
        value = tk.StringVar(value=initial)
        entry = ttk.Entry(dialog, textvariable=value, width=44)
        entry.grid(row=0, column=1, padx=8, pady=8, sticky="ew")
        result = {"value": None}

        def ok():
            result["value"] = value.get().strip()
            dialog.destroy()

        def cancel():
            dialog.destroy()

        buttons = ttk.Frame(dialog)
        buttons.grid(row=1, column=0, columnspan=2, pady=(0, 8))
        ttk.Button(buttons, text="确定", command=ok).pack(side="left", padx=4)
        ttk.Button(buttons, text="取消", command=cancel).pack(side="left", padx=4)
        entry.focus_set()
        entry.select_range(0, "end")
        dialog.bind("<Return>", lambda _event: ok())
        dialog.bind("<Escape>", lambda _event: cancel())
        self.wait_window(dialog)
        return result["value"]

    def rows_for_kind(self, kind):
        if kind == "entry":
            return self.data["entries"]
        if kind == "map":
            return self.data["maps"]
        return self.data["characters"]

    def refresh_for_kind(self, kind):
        if kind == "entry":
            self.refresh_entries()
        elif kind == "map":
            self.refresh_maps()
        else:
            self.refresh_characters()
            self.refresh_output_combo()

    def rename_item(self, item_id, kind):
        item = self.lookup_id(item_id)
        if not item:
            return
        key = "title" if kind == "entry" else "name"
        new_value = self.prompt_text("重命名", "新名称", item.get(key, ""))
        if not new_value:
            return
        item[key] = new_value
        self.save_data()
        self.refresh_for_kind(kind)

    def rename_category(self, tree, node, kind):
        old_path = self.tree_category_path(tree, node)
        old_name = old_path.split("/")[-1] if old_path else ""
        new_name = self.prompt_text("重命名分类", "新分类名", old_name)
        if not new_name or not old_path:
            return
        parent_path = "/".join(old_path.split("/")[:-1])
        new_path = f"{parent_path}/{new_name}" if parent_path else new_name
        self.replace_category_prefix(kind, old_path, new_path)

    def add_child_category(self, tree, node, kind):
        base = self.tree_category_path(tree, node)
        name = self.prompt_text("添加子分类", "分类名", "新分类")
        if not name:
            return
        category = f"{base}/{name}" if base else name
        self.add_placeholder_category_item(kind, category)

    def add_sibling_category(self, tree, node, kind):
        base = self.tree_category_path(tree, node)
        parent = "/".join(base.split("/")[:-1])
        name = self.prompt_text("添加同级分类", "分类名", "新分类")
        if not name:
            return
        category = f"{parent}/{name}" if parent else name
        self.add_placeholder_category_item(kind, category)

    def add_top_category(self, kind):
        name = self.prompt_text("添加顶级分类", "分类名", "新分类")
        if name:
            self.add_placeholder_category_item(kind, name)

    def add_placeholder_category_item(self, kind, category):
        if kind == "entry":
            self.create_entry(category=category, title=f"{category.split('/')[-1]} 示例条目")
        else:
            self.create_character(category=category, name=f"{category.split('/')[-1]} 示例角色")

    def add_item_under_category(self, tree, node, kind):
        category = self.tree_category_path(tree, node)
        if kind == "entry":
            self.create_entry(category=category)
        elif kind == "map":
            self.create_map()
        else:
            self.create_character(category=category)

    def add_child_item(self, parent_id, kind):
        parent = self.lookup_id(parent_id)
        if not parent:
            return
        if kind == "entry":
            self.create_entry(category=parent.get("category", "未分类"), parent=parent_id)
        elif kind == "map":
            self.create_map(parent=parent_id)
        else:
            self.status_var.set("角色不能作为父条目，请在分类下添加角色")

    def add_sibling_item(self, sibling_id, kind):
        sibling = self.lookup_id(sibling_id)
        if not sibling:
            return
        if kind == "entry":
            self.create_entry(category=sibling.get("category", "未分类"), parent=sibling.get("parent", ""))
        elif kind == "map":
            self.create_map(parent=sibling.get("parent", ""))
        else:
            self.create_character(category=sibling.get("category", "未分类"))

    def add_top_item(self, kind):
        if kind == "entry":
            self.create_entry()
        elif kind == "map":
            self.create_map()
        else:
            self.create_character()

    def delete_item_by_id(self, item_id, kind):
        item = self.lookup_id(item_id)
        if not item:
            return
        label = item.get("title", item.get("name", item_id))
        if not messagebox.askyesno("确认删除", f"删除 {label}？"):
            return
        self.push_undo_state()
        if kind == "entry":
            self.data["entries"] = [x for x in self.data.get("entries", []) if x["id"] != item_id]
            self.selected_entry_id = None
        elif kind == "map":
            self.data["maps"] = [x for x in self.data.get("maps", []) if x["id"] != item_id]
            self.selected_map_id = None
        else:
            self.data["characters"] = [x for x in self.data.get("characters", []) if x["id"] != item_id]
            self.selected_character_id = None
        for row in self.data.get("entries", []) + self.data.get("maps", []):
            if row.get("parent") == item_id:
                row["parent"] = ""
        self.save_data()
        self.refresh_for_kind(kind)

    def replace_category_prefix(self, kind, old_path, new_path):
        prefix = old_path + "/"
        affected = [
            item for item in self.rows_for_kind(kind)
            if item.get("category", "") == old_path or item.get("category", "").startswith(prefix)
        ]
        if not affected:
            return
        self.push_undo_state()
        self.apply_category_prefix(kind, old_path, new_path)
        self.save_data()
        self.refresh_for_kind(kind)
        self.status_var.set(f"分类已移动：{old_path} → {new_path}")

    def apply_category_prefix(self, kind, old_path, new_path):
        prefix = old_path + "/"
        for item in self.rows_for_kind(kind):
            category = item.get("category", "")
            if category == old_path:
                item["category"] = new_path
            elif category.startswith(prefix):
                item["category"] = new_path + category[len(old_path):]

    def start_tree_drag(self, event, tree, kind):
        node = tree.identify_row(event.y)
        if node:
            nodes = self.drag_source_nodes(tree, node)
            self.drag_info = {"tree": tree, "kind": kind, "node": node, "nodes": nodes}
            if node in tree.selection() and len(tree.selection()) > 1:
                return "break"

    def update_tree_drag(self, event, tree, kind):
        if not self.drag_info or self.drag_info.get("tree") is not tree:
            return
        target = tree.identify_row(event.y)
        self.set_drag_target(tree, target)

    def set_drag_target(self, tree, target):
        if self.drag_target and tree.exists(self.drag_target):
            tags = tuple(t for t in tree.item(self.drag_target, "tags") if t != "drop_target")
            tree.item(self.drag_target, tags=tags)
        self.drag_target = target
        if target and tree.exists(target):
            tags = tuple(tree.item(target, "tags"))
            if "drop_target" not in tags:
                tree.item(target, tags=tags + ("drop_target",))

    def clear_drag_target(self, tree):
        self.set_drag_target(tree, None)

    def finish_tree_drag(self, event, tree, kind):
        if not self.drag_info or self.drag_info.get("tree") is not tree:
            return
        source = self.drag_info["node"]
        sources = self.drag_info.get("nodes", [source])
        target = tree.identify_row(event.y)
        self.drag_info = None
        self.clear_drag_target(tree)
        if not source or not target or source == target:
            return
        sources = self.normalize_drag_sources(tree, sources)
        if not sources:
            return
        if target in sources:
            return
        source = sources[0]
        if len(sources) > 1:
            self.move_nodes(tree, sources, target, kind)
            return
        if self.tree_node_type(tree, source) == "category":
            self.move_category(tree, source, target, kind)
        elif self.tree_node_type(tree, source) == "item":
            self.move_item(tree, source, target, kind)

    def drag_source_nodes(self, tree, node):
        selected = [x for x in tree.selection() if tree.exists(x)]
        if node in selected:
            return selected
        return [node]

    def normalize_drag_sources(self, tree, sources):
        existing = []
        seen = set()
        for node in sources:
            if node and tree.exists(node) and node not in seen:
                existing.append(node)
                seen.add(node)
        category_paths = [
            self.tree_category_path(tree, node)
            for node in existing
            if self.tree_node_type(tree, node) == "category"
        ]
        normalized = []
        for node in existing:
            if self.tree_node_type(tree, node) == "category":
                path = self.tree_category_path(tree, node)
                if any(path.startswith(other + "/") for other in category_paths if other and other != path):
                    continue
            else:
                item = self.lookup_id(node)
                item_category = item.get("category", "") if item else ""
                if any(item_category == path or item_category.startswith(path + "/") for path in category_paths if path):
                    continue
            normalized.append(node)
        return normalized

    def drag_source_label(self, tree, nodes):
        nodes = self.normalize_drag_sources(tree, nodes)
        if len(nodes) == 1:
            return self.drag_label(tree, nodes[0])
        return f"{len(nodes)} 个选中项"

    def drag_label(self, tree, node):
        if not node:
            return "空白"
        node_type = self.tree_node_type(tree, node)
        if node_type == "category":
            return f"分类 {self.tree_category_path(tree, node)}"
        item = self.lookup_id(node)
        if item:
            return item.get("title", item.get("name", node))
        return node

    def drop_target_label(self, tree, node, kind):
        if self.tree_node_type(tree, node) == "category":
            return f"分类 {self.tree_category_path(tree, node)}"
        item = self.lookup_id(node)
        if not item:
            return "未知目标"
        if kind == "character":
            return f"无效目标：角色不能作为目录（{item.get('name', node)}）"
        return f"子条目目标 {item.get('title', node)}"

    def move_category(self, tree, source, target, kind):
        old_path = self.tree_category_path(tree, source)
        if not old_path:
            return
        new_path = self.category_drop_path(tree, old_path, target, kind)
        if new_path is None:
            return
        if new_path != old_path and not new_path.startswith(old_path + "/"):
            self.replace_category_prefix(kind, old_path, new_path)

    def category_drop_path(self, tree, old_path, target, kind):
        name = old_path.split("/")[-1]
        if self.tree_node_type(tree, target) == "category":
            target_path = self.tree_category_path(tree, target)
            return f"{target_path}/{name}" if target_path else name
        if kind == "character":
            self.status_var.set("角色不能作为目录；分类只能拖到其他分类下。")
            return None
        target_item = self.lookup_id(target)
        target_path = target_item.get("category", "") if target_item else ""
        return f"{target_path}/{name}" if target_path else name

    def move_item(self, tree, source, target, kind):
        item = self.lookup_id(source)
        if not item:
            return
        old_category = item.get("category", "")
        old_parent = item.get("parent", "")
        old_level = item.get("level", 1)
        change = self.item_move_change(tree, source, target, kind)
        if not change:
            return
        new_category, new_parent, new_level = change
        if old_category == new_category and old_parent == new_parent and old_level == new_level:
            return
        self.push_undo_state()
        item["category"] = new_category
        item["parent"] = new_parent
        item["level"] = new_level
        self.save_data()
        self.refresh_for_kind(kind)
        if kind == "map":
            self.status_var.set(f"已移动地图到：{item.get('parent') or '顶级'}")
        else:
            self.status_var.set(f"已移动到：{item.get('category', '')}" + (f" / parent={item.get('parent')}" if item.get("parent") else ""))

    def item_move_change(self, tree, source, target, kind):
        item = self.lookup_id(source)
        if not item:
            return None
        old_level = item.get("level", 1)
        if self.tree_node_type(tree, target) == "category":
            if kind == "map":
                return None
            return self.tree_category_path(tree, target), "", old_level
        if kind == "character":
            self.status_var.set("角色不能拖到角色下作为子角色；请拖到分类目录中。")
            return None
        target_item = self.lookup_id(target)
        if not target_item:
            return None
        if kind == "entry" and self.parented_item_is_descendant_or_self(target, source, "entries"):
            self.status_var.set("不能把知识条目挂载到自己或自己的子条目下")
            return None
        if kind == "map" and self.parented_item_is_descendant_or_self(target, source, "maps"):
            self.status_var.set("不能把地图挂载到自己或自己的子地图下")
            return None
        new_category = "" if kind == "map" else target_item.get("category", item.get("category", "未分类"))
        new_parent = target
        if kind == "map":
            try:
                new_level = self.map_level_from_parent(target, fallback=item.get("level", 1))
            except ValueError:
                return None
        else:
            new_level = self.level_from_parent(target, fallback=item.get("level", 1)) if kind == "entry" else old_level
        return new_category, new_parent, new_level

    def parented_item_is_descendant_or_self(self, candidate_id, ancestor_id, data_key):
        if candidate_id == ancestor_id:
            return True
        entries = {x["id"]: x for x in self.data.get(data_key, [])}
        seen = set()
        current = entries.get(candidate_id)
        while current:
            parent_id = current.get("parent", "")
            if not parent_id:
                return False
            if parent_id == ancestor_id:
                return True
            if parent_id in seen:
                return False
            seen.add(parent_id)
            current = entries.get(parent_id)
        return False

    def move_nodes(self, tree, sources, target, kind):
        changes = []
        category_moves = []
        sources = self.normalize_drag_sources(tree, sources)
        for source in sources:
            if self.tree_node_type(tree, source) == "category":
                old_path = self.tree_category_path(tree, source)
                new_path = self.category_drop_path(tree, old_path, target, kind)
                if not old_path or new_path is None:
                    continue
                if new_path == old_path or new_path.startswith(old_path + "/"):
                    continue
                category_moves.append((old_path, new_path))
            elif self.tree_node_type(tree, source) == "item":
                item = self.lookup_id(source)
                change = self.item_move_change(tree, source, target, kind)
                if not item or not change:
                    continue
                new_category, new_parent, new_level = change
                old_state = (item.get("category", ""), item.get("parent", ""), item.get("level", 1))
                if old_state != (new_category, new_parent, new_level):
                    changes.append((item, new_category, new_parent, new_level))
        if not category_moves and not changes:
            self.status_var.set("没有可移动的选中项")
            return
        self.push_undo_state()
        for old_path, new_path in category_moves:
            self.apply_category_prefix(kind, old_path, new_path)
        for item, new_category, new_parent, new_level in changes:
            item["category"] = new_category
            item["parent"] = new_parent
            item["level"] = new_level
        self.save_data()
        self.refresh_for_kind(kind)
        moved_ids = [item["id"] for item, _new_category, _new_parent, _new_level in changes]
        if moved_ids:
            tree.selection_set(moved_ids)
            tree.see(moved_ids[-1])
        self.status_var.set(f"已批量移动 {len(category_moves) + len(changes)} 个选中项")

    def all_categories(self):
        categories = set()
        for row in self.data.get("entries", []) + self.data.get("characters", []):
            category = row.get("category", "")
            if not category:
                continue
            parts = [p for p in category.split("/") if p]
            for i in range(1, len(parts) + 1):
                categories.add("/".join(parts[:i]))
        return sorted(categories)

    def all_ids(self):
        return [x["id"] for x in self.data.get("entries", [])] + [
            x["id"] for x in self.data.get("characters", [])
        ] + [x["id"] for x in self.data.get("maps", [])] + [x["id"] for x in self.rules_data.get("rules", [])]

    def bind_category_autocomplete(self, widget):
        widget.bind("<Tab>", lambda event, w=widget: self.autocomplete_category(w))

    def autocomplete_category(self, widget):
        value = widget.get().strip()
        candidates = [x for x in self.all_categories() if x.startswith(value)]
        if not candidates:
            return "break"
        if len(candidates) == 1:
            widget.delete(0, "end")
            widget.insert(0, candidates[0])
            widget.icursor("end")
            return "break"
        common = self.common_prefix(candidates)
        if common and common != value:
            widget.delete(0, "end")
            widget.insert(0, common)
            widget.icursor("end")
        else:
            messagebox.showinfo("分类候选", "\n".join(candidates[:30]))
        return "break"

    def common_prefix(self, values):
        if not values:
            return ""
        prefix = values[0]
        for value in values[1:]:
            while not value.startswith(prefix) and prefix:
                prefix = prefix[:-1]
        return prefix

    def bind_reference_entry(self, widget, candidates_func=None):
        widget.bind("<Motion>", lambda event, w=widget: self.preview_reference_from_entry(event, w))
        widget.bind("<Leave>", lambda _event: self.preview.hide())
        widget.bind("<Control-Button-1>", lambda event, w=widget: self.jump_reference_from_entry(event, w))
        widget.bind("<Double-Button-1>", lambda event, w=widget: self.jump_reference_from_entry(event, w))
        widget.bind("<Tab>", lambda event, w=widget, c=candidates_func: self.autocomplete_reference_entry(w, c))

    def bind_reference_text(self, widget):
        widget.bind("<Motion>", lambda event, w=widget: self.preview_reference_from_text(event, w))
        widget.bind("<Leave>", lambda _event: self.preview.hide())
        widget.bind("<Control-Button-1>", lambda event, w=widget: self.jump_reference_from_text(event, w))
        widget.bind("<Double-Button-1>", lambda event, w=widget: self.jump_reference_from_text(event, w))
        widget.bind("<Tab>", lambda event, w=widget: self.autocomplete_reference_text(w))

    def token_at_entry(self, widget, x):
        text = widget.get()
        index = widget.index(f"@{x}")
        return self.token_at_offset(text, index)

    def token_at_text(self, widget, x, y):
        index = widget.index(f"@{x},{y}")
        line_start = f"{index} linestart"
        line_end = f"{index} lineend"
        line = widget.get(line_start, line_end)
        col = int(index.split(".")[1])
        token, start, end = self.token_at_offset(line, col)
        if not token:
            return "", None, None
        line_no = index.split(".")[0]
        return token, f"{line_no}.{start}", f"{line_no}.{end}"

    def token_at_offset(self, text, offset):
        if offset < 0:
            return "", 0, 0
        left = offset
        while left > 0 and re.match(r"[\w.\-\u4e00-\u9fff]", text[left - 1]):
            left -= 1
        right = offset
        while right < len(text) and re.match(r"[\w.\-\u4e00-\u9fff]", text[right]):
            right += 1
        token = text[left:right].strip()
        return token, left, right

    def preview_reference_from_entry(self, event, widget):
        token, _start, _end = self.token_at_entry(widget, event.x)
        self.preview_reference(token, event.x_root, event.y_root)

    def preview_reference_from_text(self, event, widget):
        token, _start, _end = self.token_at_text(widget, event.x, event.y)
        self.preview_reference(token, event.x_root, event.y_root)

    def preview_reference(self, token, x, y):
        item = self.lookup_id(token)
        if not item:
            self.preview.hide()
            return
        self.preview.show(x, y, token, self.preview_text(token, item))

    def jump_reference_from_entry(self, event, widget):
        token, _start, _end = self.token_at_entry(widget, event.x)
        self.jump_to_id(token)
        return "break"

    def jump_reference_from_text(self, event, widget):
        token, _start, _end = self.token_at_text(widget, event.x, event.y)
        self.jump_to_id(token)
        return "break"

    def autocomplete_reference_entry(self, widget, candidates_func=None):
        token, start, end = self.token_at_offset(widget.get(), widget.index("insert"))
        return self.replace_reference_token(widget, token, start, end, is_text=False, candidates_func=candidates_func)

    def autocomplete_reference_text(self, widget):
        index = widget.index("insert")
        line = widget.get(f"{index} linestart", f"{index} lineend")
        col = int(index.split(".")[1])
        token, start, end = self.token_at_offset(line, col)
        line_no = index.split(".")[0]
        return self.replace_reference_token(widget, token, f"{line_no}.{start}", f"{line_no}.{end}", is_text=True)

    def replace_reference_token(self, widget, token, start, end, is_text, candidates_func=None):
        ids = candidates_func() if candidates_func else self.all_ids()
        candidates = [x for x in ids if x.startswith(token)]
        if not candidates:
            return "break"
        replacement = candidates[0] if len(candidates) == 1 else self.common_prefix(candidates)
        if len(candidates) > 1 and replacement == token:
            messagebox.showinfo("ID 候选", "\n".join(candidates[:30]))
            return "break"
        if is_text:
            widget.delete(start, end)
            widget.insert(start, replacement)
        else:
            current = widget.get()
            widget.delete(0, "end")
            widget.insert(0, current[:start] + replacement + current[end:])
            widget.icursor(start + len(replacement))
        return "break"

    def open_knowledge_selector(self):
        knows_text = self.character_texts.get("character_knows")
        unknown_text = self.character_texts.get("character_unknown")
        if not knows_text or not unknown_text:
            return
        dialog = tk.Toplevel(self)
        dialog.title("选择角色知识")
        dialog.transient(self)
        dialog.grab_set()
        dialog.geometry("760x520")
        dialog.minsize(620, 420)
        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(1, weight=1)

        search_var = tk.StringVar()
        top = ttk.Frame(dialog, padding=(8, 8, 8, 4))
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="搜索").grid(row=0, column=0, padx=(0, 6))
        search_entry = ttk.Entry(top, textvariable=search_var)
        search_entry.grid(row=0, column=1, sticky="ew")

        body = ttk.Frame(dialog, padding=(8, 0, 8, 4))
        body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(0, weight=1)
        body.rowconfigure(0, weight=1)
        tree = ttk.Treeview(body, columns=("id", "category"), show="tree headings", selectmode="none")
        tree.heading("#0", text="知识树")
        tree.heading("id", text="ID")
        tree.heading("category", text="分类")
        tree.column("#0", width=240, stretch=True)
        tree.column("id", width=220, stretch=True)
        tree.column("category", width=180, stretch=True)
        tree.grid(row=0, column=0, sticky="nsew")
        tree.tag_configure("selector_category", foreground="#555555")
        tree.tag_configure("selector_known", foreground="#0B5394")
        tree.tag_configure("selector_unknown", foreground="#B00020")
        tree.tag_configure("selector_unchecked", foreground="#666666")
        scroll = ttk.Scrollbar(body, orient="vertical", command=tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)

        known_ids = set(self.lines("character_knows"))
        unknown_ids = set(self.lines("character_unknown")) - known_ids

        def item_label(item):
            return item.get("title", item.get("id", ""))

        def refresh_list(*_args):
            query = search_var.get().strip().lower()
            open_state = self.capture_tree_open_state(tree)
            tree.delete(*tree.get_children())
            category_nodes = {}

            def ensure_category(path):
                parent = ""
                current = ""
                for part in [x for x in path.split("/") if x]:
                    current = f"{current}/{part}" if current else part
                    iid = f"selector_category::{current}"
                    if iid not in category_nodes:
                        category_nodes[iid] = tree.insert(
                            parent,
                            "end",
                            iid=iid,
                            text=f"▸ {part}",
                            values=("", current),
                            open=True,
                            tags=("selector_category",),
                        )
                    parent = iid
                return parent

            for item in sorted(self.data.get("entries", []), key=lambda x: (x.get("category", ""), item_label(x))):
                blob = json.dumps(item, ensure_ascii=False).lower()
                if query and query not in blob:
                    continue
                item_id = item["id"]
                category = item.get("category", "未分类")
                parent = ensure_category(category)
                if item_id in known_ids:
                    mark = "✓"
                    tag = "selector_known"
                elif item_id in unknown_ids:
                    mark = "✕"
                    tag = "selector_unknown"
                else:
                    mark = "☐"
                    tag = "selector_unchecked"
                tree.insert(parent, "end", iid=item_id, text=f"{mark} {item_label(item)}", values=(item_id, category), tags=(tag,))
            self.restore_tree_open_state(tree, open_state)

        def toggle_checked(event, reverse=False):
            node = tree.identify_row(event.y)
            if not node or not self.get_entry(node):
                return
            if reverse:
                if node in unknown_ids:
                    unknown_ids.remove(node)
                    known_ids.add(node)
                elif node in known_ids:
                    known_ids.remove(node)
                else:
                    unknown_ids.add(node)
            else:
                if node in known_ids:
                    known_ids.remove(node)
                    unknown_ids.add(node)
                elif node in unknown_ids:
                    unknown_ids.remove(node)
                else:
                    known_ids.add(node)
            refresh_list()
            if tree.exists(node):
                tree.see(node)
            return "break"

        def ordered_ids(id_set):
            visible_order = []

            def walk(node):
                if self.get_entry(node) and node in id_set:
                    visible_order.append(node)
                for child in tree.get_children(node):
                    walk(child)

            for root in tree.get_children():
                walk(root)
            hidden = [item_id for item_id in id_set if item_id not in visible_order and self.get_entry(item_id)]
            return visible_order + sorted(hidden)

        def write_ids():
            known = ordered_ids(known_ids)
            unknown = ordered_ids(unknown_ids)
            knows_text.delete("1.0", "end")
            knows_text.insert("1.0", "\n".join(known))
            unknown_text.delete("1.0", "end")
            unknown_text.insert("1.0", "\n".join(unknown))
            dialog.destroy()

        buttons = ttk.Frame(dialog, padding=(8, 4, 8, 8))
        buttons.grid(row=2, column=0, sticky="ew")
        ttk.Label(buttons, text="左键：☐→✓→✕；右键：☐→✕→✓").pack(side="left", padx=3)
        ttk.Button(buttons, text="应用", command=write_ids).pack(side="right", padx=3)
        ttk.Button(buttons, text="取消", command=dialog.destroy).pack(side="right", padx=3)

        tree.bind("<Button-1>", lambda event: toggle_checked(event, reverse=False))
        tree.bind("<Button-3>", lambda event: toggle_checked(event, reverse=True))
        tree.bind("<Double-Button-1>", lambda event: toggle_checked(event, reverse=False))
        search_var.trace_add("write", refresh_list)
        refresh_list()
        search_entry.focus_set()

    def lookup_id(self, item_id):
        return self.get_entry(item_id) or self.get_character(item_id) or self.get_map(item_id) or self.get_rule(item_id)

    def preview_text(self, item_id, item):
        if item_id.startswith("knowledge."):
            content = item.get("content", "")
            return f"{item.get('title', item_id)}\n{item.get('category', '未分类')} / L{item.get('level', 1)}\n\n{content[:500]}"
        if item_id.startswith("map."):
            parent = item.get("parent") or "顶级地图"
            return f"{item.get('name', item_id)}\n{parent} / M{item.get('level', 1)}\n\n{item.get('description', '')[:500]}"
        if item_id.startswith("rule."):
            rule_type = item.get("type", "")
            label = RULE_TYPES.get(rule_type, {}).get("label", rule_type)
            return f"{item.get('name', item_id)}\n{label} / {item.get('category', '')}\n\n{item.get('description', item.get('benefit', ''))[:500]}"
        preview_parts = [
            item.get("age", ""),
            item.get("gender", ""),
            item.get("species", ""),
            item.get("bodyDescription", ""),
            item.get("clothingDescription", ""),
            item.get("personalityDescription", ""),
            item.get("description", ""),
        ]
        description = "\n".join(x for x in preview_parts if x)
        return f"{item.get('name', item_id)}\n{item.get('category', '未分类')} / R{item.get('level', 1)}\n\n{description[:500]}"

    def jump_to_id(self, item_id):
        if self.get_entry(item_id):
            self.tabs.select(0)
            self.refresh_entries()
            self.entry_tree.selection_set(item_id)
            self.entry_tree.see(item_id)
            self.selected_entry_id = item_id
            self.load_entry_form(self.get_entry(item_id))
            return
        if self.get_character(item_id):
            self.tabs.select(1)
            self.refresh_characters()
            self.character_tree.selection_set(item_id)
            self.character_tree.see(item_id)
            self.selected_character_id = item_id
            self.load_character_form(self.get_character(item_id))
            return
        if self.get_map(item_id):
            self.tabs.select(2)
            self.refresh_maps()
            self.map_tree.selection_set(item_id)
            self.map_tree.see(item_id)
            self.selected_map_id = item_id
            self.load_map_form(self.get_map(item_id))
            return
        rule = self.get_rule(item_id)
        if rule:
            rule_type = rule.get("type")
            if rule_type in self.rule_trees:
                tab_index = 3 + list(RULE_TYPES.keys()).index(rule_type)
                self.tabs.select(tab_index)
                self.refresh_rule_tree(rule_type)
                self.rule_trees[rule_type].selection_set(item_id)
                self.rule_trees[rule_type].see(item_id)
                self.selected_rule_ids[rule_type] = item_id
                self.load_rule_form(rule_type, rule)

    def get_entry(self, entry_id):
        return next((x for x in self.data.get("entries", []) if x["id"] == entry_id), None)

    def get_character(self, character_id):
        return next((x for x in self.data.get("characters", []) if x["id"] == character_id), None)

    def get_map(self, map_id):
        return next((x for x in self.data.get("maps", []) if x["id"] == map_id), None)

    def level_from_parent(self, parent_id, fallback="1"):
        if parent_id:
            parent = self.lookup_id(parent_id)
            if parent:
                return self.effective_level(parent) + 1
        try:
            return int(fallback or "1")
        except ValueError:
            messagebox.showerror("错误", "层级必须是数字，或填写有效父条目 ID 自动推导")
            raise

    def map_level_from_parent(self, parent_id, fallback="1"):
        if parent_id:
            parent = self.get_map(parent_id)
            if parent:
                return self.effective_level(parent) + 1
            messagebox.showerror("错误", "父地图 ID 必须为空或填写有效地图 ID")
            raise ValueError
        try:
            return int(fallback or "1")
        except ValueError:
            messagebox.showerror("错误", "层级必须是数字，或填写有效父地图 ID 自动推导")
            raise

    def on_entry_select(self, _event=None):
        selected = self.entry_tree.selection()
        if not selected:
            return
        entry = self.get_entry(selected[0])
        if entry:
            self.selected_entry_id = entry["id"]
            self.load_entry_form(entry)

    def load_entry_form(self, entry):
        self.entry_vars["id"].set(entry.get("id", ""))
        self.entry_vars["title"].set(entry.get("title", ""))
        self.entry_vars["category"].set(entry.get("category", ""))
        self.entry_vars["parent"].set(entry.get("parent", ""))
        self.entry_vars["level"].set(str(entry.get("level", 1)))
        self.entry_vars["tags"].set(", ".join(entry.get("tags", [])))
        self.entry_vars["related"].set(", ".join(entry.get("related", [])))
        self.entry_content.delete("1.0", "end")
        self.entry_content.insert("1.0", entry.get("content", ""))

    def create_entry(self, category="未分类", parent="", title="新知识条目"):
        base = "knowledge.new_entry"
        entry_id = base
        i = 1
        while self.get_entry(entry_id):
            i += 1
            entry_id = f"{base}_{i}"
        entry = {
            "id": entry_id,
            "title": title,
            "category": category or "未分类",
            "parent": parent,
            "level": self.level_from_parent(parent, fallback="1") if parent else 1,
            "content": "",
            "tags": [],
            "related": [],
        }
        self.data.setdefault("entries", []).append(entry)
        self.selected_entry_id = entry_id
        self.refresh_entries()
        self.entry_tree.selection_set(entry_id)
        self.load_entry_form(entry)
        self.save_data()

    def new_entry(self):
        self.create_entry()

    def sync_entry_form(self, show_errors=True):
        entry_id = self.entry_vars["id"].get().strip()
        if not entry_id:
            if show_errors:
                messagebox.showerror("错误", "ID 不能为空")
            return None
        existing = self.get_entry(entry_id)
        if existing is None and self.selected_entry_id and self.selected_entry_id != entry_id:
            existing = self.get_entry(self.selected_entry_id)
        if existing is None:
            existing = {}
            self.data.setdefault("entries", []).append(existing)
        parent_id = self.entry_vars["parent"].get().strip()
        try:
            level = self.level_from_parent(parent_id, fallback=self.entry_vars["level"].get().strip() or "1")
        except ValueError:
            return None
        existing.update(
            {
                "id": entry_id,
                "title": self.entry_vars["title"].get().strip() or entry_id,
                "category": self.entry_vars["category"].get().strip() or "未分类",
                "parent": parent_id,
                "level": level,
                "content": self.entry_content.get("1.0", "end").strip(),
                "tags": self.split_list(self.entry_vars["tags"].get()),
                "related": self.split_list(self.entry_vars["related"].get()),
            }
        )
        self.selected_entry_id = entry_id
        return entry_id

    def save_entry_form(self):
        entry_id = self.sync_entry_form()
        if not entry_id:
            return
        self.save_data()
        self.refresh_entries()
        self.show_save_success(entry_id)

    def delete_entry(self):
        if not self.selected_entry_id:
            return
        if not messagebox.askyesno("确认删除", f"删除条目 {self.selected_entry_id}？"):
            return
        self.push_undo_state()
        self.data["entries"] = [x for x in self.data.get("entries", []) if x["id"] != self.selected_entry_id]
        self.selected_entry_id = None
        self.save_data()
        self.refresh_entries()

    def on_map_select(self, _event=None):
        selected = self.map_tree.selection()
        if not selected:
            return
        item = self.get_map(selected[0])
        if item:
            self.selected_map_id = item["id"]
            self.load_map_form(item)

    def load_map_form(self, item):
        self.map_vars["id"].set(item.get("id", ""))
        self.map_vars["name"].set(item.get("name", ""))
        self.map_vars["parent"].set(item.get("parent", ""))
        self.map_vars["level"].set(str(item.get("level", 1)))
        self.map_vars["relatedCharacters"].set(", ".join(item.get("relatedCharacters", [])))
        self.map_description.delete("1.0", "end")
        self.map_description.insert("1.0", item.get("description", ""))

    def create_map(self, parent="", name="新地图"):
        base = "map.new_map"
        map_id = base
        i = 1
        while self.get_map(map_id):
            i += 1
            map_id = f"{base}_{i}"
        item = {
            "id": map_id,
            "name": name,
            "category": "",
            "parent": parent,
            "level": self.map_level_from_parent(parent, fallback="1") if parent else 1,
            "description": "",
            "relatedCharacters": [],
        }
        self.data.setdefault("maps", []).append(item)
        self.selected_map_id = map_id
        self.refresh_maps()
        self.map_tree.selection_set(map_id)
        self.load_map_form(item)
        self.save_data()

    def new_map(self):
        self.create_map()

    def sync_map_form(self, show_errors=True):
        map_id = self.map_vars["id"].get().strip()
        if not map_id:
            if show_errors:
                messagebox.showerror("错误", "ID 不能为空")
            return None
        existing = self.get_map(map_id)
        if existing is None and self.selected_map_id and self.selected_map_id != map_id:
            existing = self.get_map(self.selected_map_id)
        if existing is None:
            existing = {}
            self.data.setdefault("maps", []).append(existing)
        parent_id = self.map_vars["parent"].get().strip()
        try:
            level = self.map_level_from_parent(parent_id, fallback=self.map_vars["level"].get().strip() or "1")
        except ValueError:
            return None
        existing.update(
            {
                "id": map_id,
                "name": self.map_vars["name"].get().strip() or map_id,
                "category": "",
                "parent": parent_id,
                "level": level,
                "description": self.map_description.get("1.0", "end").strip(),
                "relatedCharacters": self.split_list(self.map_vars["relatedCharacters"].get()),
            }
        )
        self.selected_map_id = map_id
        return map_id

    def save_map_form(self):
        map_id = self.sync_map_form()
        if not map_id:
            return
        self.save_data()
        self.refresh_maps()
        self.show_save_success(map_id)

    def delete_map(self):
        if not self.selected_map_id:
            return
        if not messagebox.askyesno("确认删除", f"删除地图 {self.selected_map_id}？"):
            return
        self.push_undo_state()
        self.data["maps"] = [x for x in self.data.get("maps", []) if x["id"] != self.selected_map_id]
        for row in self.data.get("maps", []):
            if row.get("parent") == self.selected_map_id:
                row["parent"] = ""
        self.selected_map_id = None
        self.save_data()
        self.refresh_maps()

    def on_character_select(self, _event=None):
        selected = self.character_tree.selection()
        if not selected:
            return
        ch = self.get_character(selected[0])
        if ch:
            self.selected_character_id = ch["id"]
            self.load_character_form(ch)

    def load_character_form(self, ch):
        self.character_vars["id"].set(ch.get("id", ""))
        self.character_vars["name"].set(ch.get("name", ""))
        self.character_vars["category"].set(ch.get("category", ""))
        self.character_vars["level"].set(str(ch.get("level", 1)))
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

    def set_text(self, name, value):
        text = self.character_texts[name]
        text.delete("1.0", "end")
        text.insert("1.0", value)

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
        existing.update(
            {
                "id": character_id,
                "name": self.character_vars["name"].get().strip() or character_id,
                "category": self.character_vars["category"].get().strip() or "未分类",
                "level": level,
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
        existing.update(extra)
        self.selected_character_id = character_id
        return character_id

    def save_character_form(self):
        character_id = self.sync_character_form()
        if not character_id:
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

    def split_list(self, value):
        return [x.strip() for x in re.split(r"[,，\n]", value) if x.strip()]

    def lines(self, text_name):
        return [x.strip() for x in self.character_texts[text_name].get("1.0", "end").splitlines() if x.strip()]

    def generate_context(self):
        raw = self.output_character_var.get()
        if not raw:
            return
        character_id = raw.split("|", 1)[0].strip()
        ch = self.get_character(character_id)
        if not ch:
            return
        knowledge = {x["id"]: x for x in self.data.get("entries", [])}
        parts = [f"# {ch.get('name', ch['id'])}", ""]
        if ch.get("age") or ch.get("gender") or ch.get("species") or ch.get("bodyDescription") or ch.get("clothingDescription"):
            parts.append("## 外貌描述")
            body_lines = []
            if ch.get("age"):
                body_lines.append(f"- 年龄：{ch['age']}")
            if ch.get("gender"):
                body_lines.append(f"- 性别：{ch['gender']}")
            if ch.get("species"):
                body_lines.append(f"- 种族：{ch['species']}")
            if ch.get("bodyDescription"):
                body_lines.append(f"- 身体补充：{ch['bodyDescription']}")
            if body_lines:
                parts += ["### 身体", "\n".join(body_lines), ""]
            if ch.get("clothingDescription"):
                parts += ["### 服装", ch["clothingDescription"], ""]
        if ch.get("personalityDescription") or ch.get("description"):
            parts += ["## 性格描述", ch.get("personalityDescription") or ch.get("description", ""), ""]
        if ch.get("personalHistory"):
            parts += ["## 个人经历", ch["personalHistory"], ""]
        if ch.get("speechStyle"):
            parts += ["## 说话风格", ch["speechStyle"], ""]
        if ch.get("dnd3r"):
            parts += self.format_3r_context(ch.get("dnd3r", {}))
        extra = {k: v for k, v in ch.items() if k not in CORE_CHARACTER_KEYS}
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
        for kid in ch.get("knows", []):
            item = knowledge.get(kid)
            if item:
                parts.append(f"- **{item.get('title', kid)}**（{item.get('category', '未分类')} / L{item.get('level', 1)}）：{item.get('content', '')}")
            else:
                parts.append(f"- 缺失知识条目：{kid}")
        parts.append("")
        if ch.get("misunderstandings"):
            parts.append("## 误解")
            for item in ch["misunderstandings"]:
                parts.append(f"- {item}")
            parts.append("")
        if ch.get("unknown"):
            parts.append("## 不知道的信息")
            parts.append("角色不应主动表现出知道以下信息：")
            for kid in ch["unknown"]:
                item = knowledge.get(kid)
                title = item.get("title", kid) if item else kid
                parts.append(f"- {title}")
            parts.append("")
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", "\n".join(parts))
        self.load_3r_panel_for_selected()

    def format_3r_context(self, data):
        labels = [
            ("race", "种族"),
            ("classes", "职业"),
            ("feats", "专长"),
            ("spells", "魔法"),
            ("items", "物品"),
        ]
        parts = ["## 3R 规则栏位"]
        has_content = False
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
            parts.extend(self.build_3r_tasks(data))
            parts.append("")
            return parts
        return []

    def copy_output(self):
        text = self.output_text.get("1.0", "end").strip()
        self.clipboard_clear()
        self.clipboard_append(text)

    def export_output(self):
        path = filedialog.asksaveasfilename(
            title="导出角色上下文",
            defaultextension=".txt",
            filetypes=[("Text", "*.txt"), ("Markdown", "*.md"), ("All files", "*.*")],
        )
        if not path:
            return
        Path(path).write_text(self.output_text.get("1.0", "end").strip(), encoding="utf-8")

    def open_file(self):
        path = filedialog.askopenfilename(
            title="导入旧版单文件知识库 JSON",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        self.data_path = Path(path)
        self.data = self.load_data(self.data_path)
        self.clear_history()
        self.refresh_all()

    def open_folder(self):
        path = filedialog.askdirectory(title="打开知识库文件夹")
        if not path:
            return
        self.data_path = Path(path)
        self.rules_path = self.data_path / RULES_DIR
        self.data = self.load_data(self.data_path)
        self.rules_data = self.load_rules(self.rules_path)
        self.clear_history()
        self.refresh_all()

    def save_current(self):
        if not self.sync_current_form():
            return
        saved_files = self.save_workspace(only_changed=True)
        self.show_save_all_success(saved_files)

    def sync_current_form(self):
        current_tab = self.tabs.index(self.tabs.select())
        if current_tab == 0 and self.selected_entry_id:
            return self.sync_entry_form() is not None
        if current_tab == 1 and self.selected_character_id:
            return self.sync_character_form() is not None
        if current_tab == 2 and self.selected_map_id:
            return self.sync_map_form() is not None
        return True

    def save_as(self):
        path = filedialog.askdirectory(title="另存到知识库文件夹")
        if not path:
            return
        base_path = Path(path)
        self.data_path = base_path
        self.rules_path = base_path / RULES_DIR
        saved_files = self.save_workspace(self.data_path, self.rules_path, only_changed=False)
        self.clear_history()
        self.refresh_all()
        self.show_save_all_success(saved_files)

    def validate_refs(self):
        if not self.sync_current_form():
            return
        entry_by_id = {x["id"]: x for x in self.data.get("entries", [])}
        character_by_id = {x["id"]: x for x in self.data.get("characters", [])}
        map_by_id = {x["id"]: x for x in self.data.get("maps", [])}
        entry_ids = set(entry_by_id)
        character_ids = set(character_by_id)
        map_ids = set(map_by_id)
        all_ids = entry_ids | character_ids | map_ids
        problems = []
        changes = []
        changed_ids = set()

        def mark_changed(item_id, message):
            changed_ids.add(item_id)
            changes.append(message)

        def append_unique_list(item, key, value, message):
            values = item.setdefault(key, [])
            if not isinstance(values, list):
                values = [str(values)] if values else []
                item[key] = values
            if value not in values:
                values.append(value)
                mark_changed(item["id"], message)

        def normalize_entry_level(entry, visiting=None):
            visiting = visiting or set()
            entry_id = entry["id"]
            parent_id = entry.get("parent", "")
            if not parent_id:
                expected_level = 1
            elif parent_id not in entry_by_id:
                problems.append(f"知识 {entry_id} 的 parent 缺失：{parent_id}")
                expected_level = 1
            elif entry_id in visiting:
                old_parent = entry.get("parent", "")
                old_category = entry.get("category", "")
                entry["parent"] = ""
                entry["category"] = "其他知识"
                expected_level = 1
                mark_changed(entry_id, f"知识 {entry_id} 清除循环 parent：{old_parent}，分类 {old_category} -> 其他知识")
            else:
                visiting.add(entry_id)
                expected_level = normalize_entry_level(entry_by_id[parent_id], visiting) + 1
                visiting.remove(entry_id)
            old_level = self.parse_int(entry.get("level", 1), 1)
            if old_level != expected_level:
                entry["level"] = expected_level
                mark_changed(entry_id, f"知识 {entry_id} 层级：L{old_level} -> L{expected_level}")
            return expected_level

        def normalize_map_level(item, visiting=None):
            visiting = visiting or set()
            item_id = item["id"]
            if item.get("category"):
                old_category = item.get("category", "")
                item["category"] = ""
                mark_changed(item_id, f"地图 {item_id} 清除分类路径：{old_category}")
            parent_id = item.get("parent", "")
            if not parent_id:
                expected_level = 1
            elif parent_id not in map_by_id:
                problems.append(f"地图 {item_id} 的 parent 缺失：{parent_id}")
                expected_level = 1
            elif item_id in visiting:
                old_parent = item.get("parent", "")
                item["parent"] = ""
                item["category"] = ""
                expected_level = 1
                mark_changed(item_id, f"地图 {item_id} 清除循环 parent：{old_parent}，挂载为顶级地图")
            else:
                visiting.add(item_id)
                expected_level = normalize_map_level(map_by_id[parent_id], visiting) + 1
                visiting.remove(item_id)
            old_level = self.parse_int(item.get("level", 1), 1)
            if old_level != expected_level:
                item["level"] = expected_level
                mark_changed(item_id, f"地图 {item_id} 层级：M{old_level} -> M{expected_level}")
            return expected_level

        for entry in self.data.get("entries", []):
            normalize_entry_level(entry)
            for rid in entry.get("related", []):
                if rid not in all_ids:
                    problems.append(f"知识 {entry['id']} 的 related 缺失：{rid}")
        for item in self.data.get("maps", []):
            normalize_map_level(item)
            for rid in item.get("relatedCharacters", []):
                if rid not in character_ids:
                    problems.append(f"地图 {item['id']} 的 relatedCharacters 缺失：{rid}")
        for ch in self.data.get("characters", []):
            parent = ch.get("parent", "")
            if parent:
                ch.pop("parent", None)
                mark_changed(ch["id"], f"角色 {ch['id']} 清除父条目：{parent}")
            for kid in ch.get("knows", []):
                if kid in entry_by_id:
                    append_unique_list(
                        entry_by_id[kid],
                        "related",
                        ch["id"],
                        f"知识 {kid} related 补充角色：{ch['id']}（知道）",
                    )
                else:
                    problems.append(f"角色 {ch['id']} 的 knows 缺失：{kid}")
            for kid in ch.get("unknown", []):
                if kid in entry_by_id:
                    append_unique_list(
                        entry_by_id[kid],
                        "related",
                        ch["id"],
                        f"知识 {kid} related 补充角色：{ch['id']}（不知道）",
                    )
                else:
                    problems.append(f"角色 {ch['id']} 的 unknown 缺失：{kid}")

        saved_files = self.save_data(only_changed=True)
        self.refresh_all()
        shown_changes = changes[:20]
        omitted_changes = max(0, len(changes) - len(shown_changes))
        shown_problems = problems[:20]
        omitted_problems = max(0, len(problems) - len(shown_problems))
        report = []
        if shown_changes:
            report.append("已自动修正：")
            report.extend(f"- {x}" for x in shown_changes)
            if omitted_changes:
                report.append(f"... 省略 {omitted_changes} 条修正")
        else:
            report.append("没有需要自动修正的内容。")
        if shown_problems:
            report.append("")
            report.append("仍需手动处理：")
            report.extend(f"- {x}" for x in shown_problems)
            if omitted_problems:
                report.append(f"... 省略 {omitted_problems} 条问题")
        report.append("")
        report.append(f"修改条目数：{len(changed_ids)}")
        report.append(f"修改文件数：{len(saved_files)}")
        title = "整体校验完成" if not problems else "整体校验完成：仍有问题"
        message = "\n".join(report)
        if problems:
            messagebox.showwarning(title, message)
        else:
            messagebox.showinfo(title, message)


if __name__ == "__main__":
    app = KnowledgeApp()
    app.mainloop()
