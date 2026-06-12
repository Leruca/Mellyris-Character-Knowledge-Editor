import os
import tkinter as tk
from tkinter import messagebox, ttk

from app.constants import RULE_TYPES
from app.money import coin_parts_from_copper, copper_from_coin_parts, parse_weight_value
from app.rule_logic import (
    create_rule_item,
    get_rule as find_rule,
    normalize_rule_form_data,
    replace_rule_category_prefix as replace_rule_category_prefix_data,
    rules_for_type as filter_rules_for_type,
)


class RuleUIMixin:
    def create_rule_tabs(self):
        self.rule_trees = {}
        self.rule_forms = {}
        self.selected_rule_ids = {}
        self.integer_validate_cmd = (self.register(self.validate_integer_input), "%P")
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
            if rule_type == "items" and key == "price":
                frame = ttk.Frame(form)
                frame.grid(row=row, column=1, sticky="ew", pady=2)
                for col in range(9):
                    frame.columnconfigure(col, weight=1 if col in {1, 3, 5, 7} else 0)
                vars_by_coin = {
                    "pp": tk.StringVar(value="0"),
                    "gp": tk.StringVar(value="0"),
                    "sp": tk.StringVar(value="0"),
                    "cp": tk.StringVar(value="0"),
                    "copper": tk.StringVar(value="0"),
                }
                labels = [("pp", "铂金币"), ("gp", "金币"), ("sp", "银币"), ("cp", "铜币"), ("copper", "铜币总值")]
                for index, (coin_key, coin_label) in enumerate(labels):
                    ttk.Label(frame, text=coin_label).grid(row=0, column=index * 2, sticky="w", padx=(0, 2))
                    entry = ttk.Entry(
                        frame,
                        textvariable=vars_by_coin[coin_key],
                        width=8,
                        validate="key",
                        validatecommand=self.integer_validate_cmd,
                    )
                    entry.grid(row=0, column=index * 2 + 1, sticky="ew", padx=(0, 6))
                widgets[key] = ("money", vars_by_coin)
                self.bind_money_fields(vars_by_coin)
            elif kind == "text":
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
        return filter_rules_for_type(self.rules_data, rule_type)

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
        changed = replace_rule_category_prefix_data(self.rules_for_type(rule_type), old_path, new_path)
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
        return find_rule(self.rules_data, rule_id)

    def validate_integer_input(self, value):
        return value == "" or value.isdigit()

    def bind_money_fields(self, vars_by_coin):
        syncing = {"active": False}

        def set_var(key, value):
            vars_by_coin[key].set(str(value))

        def update_total(*_args):
            if syncing["active"]:
                return
            syncing["active"] = True
            set_var("copper", copper_from_coin_parts(vars_by_coin))
            syncing["active"] = False

        def update_parts(*_args):
            if syncing["active"]:
                return
            syncing["active"] = True
            parts = coin_parts_from_copper(vars_by_coin["copper"].get())
            for key in ["pp", "gp", "sp", "cp"]:
                set_var(key, parts[key])
            syncing["active"] = False

        for key in ["pp", "gp", "sp", "cp"]:
            vars_by_coin[key].trace_add("write", update_total)
        vars_by_coin["copper"].trace_add("write", update_parts)

    def load_rule_form(self, rule_type, rule):
        for key, (kind, widget) in self.rule_forms[rule_type].items():
            value = rule.get(key, "")
            if kind == "money":
                parts = coin_parts_from_copper(value)
                for coin_key, coin_value in parts.items():
                    widget[coin_key].set(str(coin_value))
            elif kind == "text":
                widget.delete("1.0", "end")
                widget.insert("1.0", value)
            else:
                widget.set(str(value))

    def read_rule_form(self, rule_type):
        data = {}
        for key, (kind, widget) in self.rule_forms[rule_type].items():
            if kind == "text":
                data[key] = widget.get("1.0", "end").strip()
            elif kind == "money":
                data[key] = copper_from_coin_parts(widget)
            else:
                data[key] = widget.get().strip()
        if rule_type == "items":
            data["weight"] = parse_weight_value(data.get("weight", ""))
        return normalize_rule_form_data(rule_type, data)

    def create_rule(self, rule_type, category=None, name="新条目"):
        rule = create_rule_item(self.rules_data, rule_type, category=category, name=name)
        self.selected_rule_ids[rule_type] = rule["id"]
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(rule["id"])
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
        try:
            self.save_rules()
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))
            return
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
        try:
            self.save_rules()
        except Exception as exc:
            messagebox.showerror("删除失败", str(exc))
            return
        self.refresh_rule_tree(rule_type)

    def open_rules_folder(self, rule_type):
        path = self.rules_path / rule_type
        path.mkdir(parents=True, exist_ok=True)
        try:
            os.startfile(path)
        except OSError as exc:
            messagebox.showerror("错误", f"无法打开路径：\n{exc}")
