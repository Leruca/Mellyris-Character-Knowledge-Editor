# -*- coding: utf-8 -*-
import json
import os
import tkinter as tk
from tkinter import messagebox, ttk

from app.constants import RULE_TYPES
from app.dnd_rules import (
    auto_generate_structured_rules_for_save,
    batch_generate_structured_rules,
    build_rule_structure_report,
    generate_structured_rules,
)
from app.money import parse_weight_value
from app.order_logic import assign_item_orders, move_value, sort_order_value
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
        for rule_type, spec in RULE_TYPES.items():
            self.create_rule_tab(rule_type, spec)

    def create_rule_tab(self, rule_type, spec):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text=spec["label"])
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=0)
        tab.rowconfigure(2, weight=1)

        top = ttk.Frame(tab)
        top.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Button(top, text="新建", command=lambda: self.create_rule(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="保存", command=lambda: self.save_rule_form(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="删除", command=lambda: self.delete_rule(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="打开规则文件夹", command=lambda: self.open_rules_folder(rule_type)).pack(side="left", padx=2)
        ttk.Button(top, text="高级工具", command=lambda: self.toggle_rule_advanced_tools(rule_type)).pack(side="left", padx=(12, 2))

        advanced = ttk.Frame(tab)
        advanced.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        ttk.Button(advanced, text="生成结构化规则", command=lambda: self.generate_rule_structured_json(rule_type)).pack(side="left", padx=2)
        ttk.Button(advanced, text="批量生成结构化规则", command=lambda: self.batch_generate_rule_structured_json(rule_type)).pack(side="left", padx=2)
        ttk.Button(advanced, text="结构报告", command=lambda: self.show_rule_structure_report(rule_type)).pack(side="left", padx=2)
        advanced.grid_remove()
        if not hasattr(self, "rule_advanced_frames"):
            self.rule_advanced_frames = {}
        self.rule_advanced_frames[rule_type] = advanced

        tree = ttk.Treeview(tab, show="tree")
        tree.grid(row=2, column=0, sticky="nsew", padx=(0, 8))
        tree.bind("<<TreeviewSelect>>", lambda _event, t=rule_type: self.on_rule_select(t))
        tree.bind("<Button-3>", lambda event, t=rule_type: self.show_rule_tree_menu(event, t))
        tree.bind("<ButtonPress-1>", lambda event, t=rule_type: self.start_rule_drag(event, t), add="+")
        tree.bind("<B1-Motion>", lambda event, t=rule_type: self.update_rule_drag(event, t), add="+")
        tree.bind("<ButtonRelease-1>", lambda event, t=rule_type: self.finish_rule_drag(event, t), add="+")
        tree.tag_configure("rule_category", foreground="#555555")
        tree.tag_configure("rule_item", foreground="#7A4F00")
        tree.tag_configure("drop_target", background="#D9EAF7")
        tree.tag_configure("drop_before")
        tree.tag_configure("drop_inside", background="#D9EAF7")
        tree.tag_configure("drop_after")
        self.rule_trees[rule_type] = tree

        form = ttk.Frame(tab)
        form.grid(row=2, column=1, sticky="nsew")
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
                frame, vars_by_coin = self.create_money_fields(form)
                frame.grid(row=row, column=1, sticky="ew", pady=2)
                widgets[key] = ("money", vars_by_coin)
            elif kind in {"text", "json"}:
                text = tk.Text(form, wrap="word", height=6)
                text.grid(row=row, column=1, sticky="ew", pady=2)
                widgets[key] = (kind, text)
            else:
                var = tk.StringVar()
                entry = ttk.Entry(form, textvariable=var)
                entry.grid(row=row, column=1, sticky="ew", pady=2)
                widgets[key] = ("entry", var)
        self.rule_forms[rule_type] = widgets
        self.refresh_rule_tree(rule_type)

    def rules_for_type(self, rule_type):
        return filter_rules_for_type(self.rules_data, rule_type)

    def toggle_rule_advanced_tools(self, rule_type):
        frame = getattr(self, "rule_advanced_frames", {}).get(rule_type)
        if not frame:
            return
        if frame.winfo_ismapped():
            frame.grid_remove()
        else:
            frame.grid()

    def refresh_rule_tree(self, rule_type):
        tree = self.rule_trees[rule_type]
        open_state = self.capture_tree_open_state(tree)
        tree.delete(*tree.get_children())
        nodes = {}
        for path in sorted(self.rule_category_paths(rule_type)):
            parent = ""
            current = ""
            for part in [p for p in path.split("/") if p]:
                current = f"{current}/{part}" if current else part
                category_iid = f"rule_category::{rule_type}::{current}"
                if category_iid not in nodes:
                    nodes[category_iid] = tree.insert(
                        parent,
                        "end",
                        iid=category_iid,
                        text=f"> {part}",
                        open=True,
                        values=("category", current),
                        tags=("rule_category",),
                    )
                parent = category_iid
        for rule in sorted(
            self.rules_for_type(rule_type),
            key=lambda x: (x.get("category", ""), sort_order_value(x), x.get("name", "")),
        ):
            parts = [p for p in rule.get("category", "Uncategorized").split("/") if p]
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
                        text=f"> {part}",
                        open=True,
                        values=("category", path),
                        tags=("rule_category",),
                    )
                parent = category_iid
            tree.insert(parent, "end", iid=rule["id"], text=rule.get("name", rule["id"]), tags=("rule_item",))
        self.restore_tree_open_state(tree, open_state)

    def on_rule_select(self, rule_type):
        tree = self.rule_trees[rule_type]
        selected = tree.selection()
        if not selected:
            return
        rule_id = selected[0]
        if self.rule_tree_node_type(rule_type, rule_id) != "rule":
            return
        rule = self.get_rule(rule_id)
        if rule:
            if not self.ensure_rule_selection_can_change(rule_type, rule_id):
                return
            self.selected_rule_ids[rule_type] = rule_id
            self.load_rule_form(rule_type, rule)

    def rule_tree_node_type(self, rule_type, node):
        if not node:
            return "blank"
        if self.get_rule(node):
            return "rule"
        tree = self.rule_trees[rule_type]
        if tree.exists(node):
            values = tree.item(node, "values")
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
            menu.add_command(label="上移", command=lambda: self.move_rule_order(rule_type, node, -1))
            menu.add_command(label="下移", command=lambda: self.move_rule_order(rule_type, node, 1))
            menu.add_separator()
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
        new_name = self.prompt_text("重命名分类", "新分类名称", old_name)
        if not old_path or not new_name:
            return
        parent_path = "/".join(old_path.split("/")[:-1])
        new_path = f"{parent_path}/{new_name}" if parent_path else new_name
        self.replace_rule_category_prefix(rule_type, old_path, new_path)

    def add_child_rule_category(self, rule_type, node):
        base = self.rule_tree_category_path(rule_type, node)
        name = self.prompt_text("添加子分类", "分类名称", "新分类")
        if name:
            category = f"{base}/{name}" if base else name
            self.create_rule(rule_type, category=category, name=f"{name} 新条目")

    def add_sibling_rule_category(self, rule_type, node):
        base = self.rule_tree_category_path(rule_type, node)
        parent = "/".join(base.split("/")[:-1])
        name = self.prompt_text("添加同级分类", "分类名称", "新分类")
        if name:
            category = f"{parent}/{name}" if parent else name
            self.create_rule(rule_type, category=category, name=f"{name} 新条目")

    def add_top_rule_category(self, rule_type):
        name = self.prompt_text("添加顶级分类", "分类名称", "新分类")
        if name:
            self.create_rule(rule_type, category=name, name=f"{name} 新条目")

    def replace_rule_category_prefix(self, rule_type, old_path, new_path):
        changed = replace_rule_category_prefix_data(self.rules_for_type(rule_type), old_path, new_path)
        if changed:
            self.save_rules()
            self.refresh_rule_tree(rule_type)
            self.status_var.set(f"规则分类已更新：{old_path} -> {new_path}")

    def rule_category_paths(self, rule_type):
        paths = set()
        for rule in self.rules_for_type(rule_type):
            parts = [p for p in rule.get("category", "").split("/") if p]
            for index in range(1, len(parts) + 1):
                paths.add("/".join(parts[:index]))
        return paths

    def move_rule_order(self, rule_type, rule_id, direction):
        rule = self.get_rule(rule_id)
        if not rule:
            return
        category = rule.get("category", "")
        siblings = [x for x in self.rules_for_type(rule_type) if x.get("category", "") == category]
        siblings = sorted(siblings, key=lambda x: (sort_order_value(x), x.get("name", x.get("id", ""))))
        ids = [x["id"] for x in siblings]
        moved_ids = move_value(ids, rule_id, direction)
        by_id = {x["id"]: x for x in siblings}
        assign_item_orders([by_id[x] for x in moved_ids])
        self.save_rules()
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(rule_id)
        self.rule_trees[rule_type].see(rule_id)
        self.status_var.set(f"规则已移动：{rule.get('name', rule_id)}")

    def start_rule_drag(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        node = tree.identify_row(event.y)
        if not node:
            return
        nodes = self.rule_drag_source_nodes(rule_type, node)
        self.drag_info = {"tree": tree, "kind": "rule", "rule_type": rule_type, "node": node, "nodes": nodes}

    def update_rule_drag(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        if not self.drag_info or self.drag_info.get("tree") is not tree or self.drag_info.get("kind") != "rule":
            return
        target = tree.identify_row(event.y)
        zone = self.valid_rule_drop_zone(rule_type, self.drag_info.get("nodes", []), target, event.y)
        self.drag_info["drop_zone"] = zone
        self.set_drag_target(tree, target, zone)

    def finish_rule_drag(self, event, rule_type):
        tree = self.rule_trees[rule_type]
        if not self.drag_info or self.drag_info.get("tree") is not tree or self.drag_info.get("kind") != "rule":
            return
        source = self.drag_info["node"]
        sources = self.normalize_rule_drag_sources(rule_type, self.drag_info.get("nodes", [source]))
        target = tree.identify_row(event.y)
        zone = self.valid_rule_drop_zone(rule_type, sources, target, event.y) or self.drag_info.get("drop_zone")
        self.drag_info = None
        self.clear_drag_target(tree)
        if not source or not target or target in sources or not sources or not zone:
            return
        if zone in {"before", "after"}:
            self.reorder_rule_drop_nodes(rule_type, sources, target, zone)
            return
        self.move_rule_nodes(rule_type, sources, target)

    def reorder_rule_drop_nodes(self, rule_type, sources, target, zone):
        target_type = self.rule_tree_node_type(rule_type, target)
        source_type = self.rule_tree_node_type(rule_type, sources[0])
        if any(self.rule_tree_node_type(rule_type, node) != source_type for node in sources):
            self.status_var.set("不能混合排序不同类型的规则节点。")
            return
        if source_type == "rule" and target_type == "rule":
            self.reorder_rules(rule_type, sources, target, zone)
        else:
            self.status_var.set("这里只能排序规则条目。")

    def reorder_rules(self, rule_type, sources, target, zone):
        target_rule = self.get_rule(target)
        source_rules = [self.get_rule(node) for node in sources]
        if not target_rule or any(rule is None for rule in source_rules):
            return
        category = target_rule.get("category", "")
        if any(rule.get("category", "") != category for rule in source_rules):
            self.status_var.set("规则只能在同一分类内排序。")
            return
        siblings = [x for x in self.rules_for_type(rule_type) if x.get("category", "") == category]
        siblings = sorted(siblings, key=lambda x: (sort_order_value(x), x.get("name", x.get("id", ""))))
        source_ids = {rule["id"] for rule in source_rules}
        ordered_ids = [rule["id"] for rule in siblings if rule["id"] not in source_ids]
        if target not in ordered_ids:
            return
        insert_at = ordered_ids.index(target) + (1 if zone == "after" else 0)
        ordered_ids[insert_at:insert_at] = [rule["id"] for rule in siblings if rule["id"] in source_ids]
        by_id = {rule["id"]: rule for rule in siblings}
        assign_item_orders([by_id[rule_id] for rule_id in ordered_ids])
        self.save_rules()
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(list(source_ids))
        self.status_var.set("规则顺序已更新。")

    def valid_rule_drop_zone(self, rule_type, sources, target, y):
        tree = self.rule_trees[rule_type]
        zone = self.drop_zone(tree, target, y)
        if not target or not zone:
            return zone
        if self.rule_tree_node_type(rule_type, target) == "category":
            return "inside"
        if any(self.rule_tree_node_type(rule_type, node) == "category" for node in sources):
            return "inside"
        return zone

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
        return f"{len(nodes)} 个规则节点"

    def rule_drag_label(self, rule_type, node):
        node_type = self.rule_tree_node_type(rule_type, node)
        if node_type == "category":
            return f"分类：{self.rule_tree_category_path(rule_type, node)}"
        rule = self.get_rule(node)
        if rule:
            return f"规则：{rule.get('name', node)}"
        return "未知"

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
            self.status_var.set("规则位置未变化。")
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
        self.status_var.set(f"已移动 {len(category_moves) + len(rule_moves)} 个规则节点。")

    def get_rule(self, rule_id):
        return find_rule(self.rules_data, rule_id)

    def load_rule_form(self, rule_type, rule):
        for key, (kind, widget) in self.rule_forms[rule_type].items():
            value = rule.get(key, "")
            if kind == "money":
                self.set_money_fields(widget, value)
            elif kind == "json":
                widget.delete("1.0", "end")
                widget.insert("1.0", json.dumps(value if isinstance(value, dict) else {}, ensure_ascii=False, indent=2))
            elif kind == "text":
                widget.delete("1.0", "end")
                widget.insert("1.0", value)
            else:
                widget.set(str(value))

    def read_rule_form(self, rule_type, show_errors=False):
        data = {}
        for key, (kind, widget) in self.rule_forms[rule_type].items():
            if kind == "json":
                raw = widget.get("1.0", "end").strip()
                if not raw:
                    data[key] = {}
                else:
                    try:
                        parsed = json.loads(raw)
                    except json.JSONDecodeError as exc:
                        if show_errors:
                            messagebox.showerror("规则 JSON 格式错误", f"{key} 必须是合法 JSON：\n{exc}")
                        raise
                    if not isinstance(parsed, dict):
                        if show_errors:
                            messagebox.showerror("规则 JSON 格式错误", f"{key} 必须是 JSON 对象。")
                        raise ValueError(f"{key} must be a JSON object")
                    data[key] = parsed
            elif kind == "text":
                data[key] = widget.get("1.0", "end").strip()
            elif kind == "money":
                data[key] = self.read_money_fields(widget)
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
        try:
            data = self.read_rule_form(rule_type, show_errors=True)
        except (json.JSONDecodeError, ValueError):
            return
        generated, problems = auto_generate_structured_rules_for_save(rule_type, data)
        if problems:
            messagebox.showerror("无法自动生成结构化规则", "\n".join(f"- {x}" for x in problems))
            return
        data["rules"] = generated
        if rule is None:
            rule = {}
            self.rules_data.setdefault("rules", []).append(rule)
        rule.clear()
        rule.update(data)
        self.selected_rule_ids[rule_type] = rule["id"]
        if not self.validate_before_save():
            return
        try:
            self.save_rules()
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))
            return
        self.refresh_rule_tree(rule_type)
        self.rule_trees[rule_type].selection_set(rule["id"])
        messagebox.showinfo("已保存", f"{self.safe_filename(rule['id'])}.json 已更新。")

    def generate_rule_structured_json(self, rule_type):
        try:
            data = self.read_rule_form(rule_type, show_errors=True)
        except (json.JSONDecodeError, ValueError):
            return
        generated, problems = generate_structured_rules(rule_type, data)
        if problems:
            messagebox.showerror("无法生成结构化规则", "\n".join(f"- {x}" for x in problems))
            return
        kind, widget = self.rule_forms[rule_type].get("rules", (None, None))
        if kind != "json" or widget is None:
            messagebox.showerror("无法生成结构化规则", "这个规则类型没有 rules JSON 字段。")
            return
        widget.delete("1.0", "end")
        widget.insert("1.0", json.dumps(generated, ensure_ascii=False, indent=2))
        self.status_var.set("结构化规则已生成，请检查后保存。")

    def batch_generate_rule_structured_json(self, rule_type):
        rules = self.rules_for_type(rule_type)
        if not rules:
            messagebox.showinfo("批量生成结构化规则", "当前标签页没有规则。")
            return
        generated_by_id, problems = batch_generate_structured_rules(rule_type, rules)
        if problems:
            shown = problems[:40]
            omitted = len(problems) - len(shown)
            message = "\n".join(f"- {x}" for x in shown)
            if omitted:
                message += f"\n... 省略 {omitted} 个问题"
            messagebox.showerror("无法批量生成结构化规则", message)
            return
        for rule in rules:
            rule["rules"] = generated_by_id[rule["id"]]
        try:
            self.save_rules()
        except Exception as exc:
            messagebox.showerror("批量生成失败", str(exc))
            return
        self.refresh_rule_tree(rule_type)
        selected_id = self.selected_rule_ids.get(rule_type)
        if selected_id and self.get_rule(selected_id):
            self.rule_trees[rule_type].selection_set(selected_id)
            self.load_rule_form(rule_type, self.get_rule(selected_id))
        messagebox.showinfo("批量生成结构化规则", f"已为 {len(rules)} 个条目生成结构化规则。")
        self.status_var.set(f"已为 {len(rules)} 个 {rule_type} 条目生成结构化规则。")

    def show_rule_structure_report(self, rule_type):
        report = "\n".join(build_rule_structure_report(self.rules_for_type(rule_type)))
        window = tk.Toplevel(self)
        window.title("规则结构报告")
        window.geometry("720x520")
        window.columnconfigure(0, weight=1)
        window.rowconfigure(0, weight=1)
        text = tk.Text(window, wrap="word")
        text.grid(row=0, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(window, orient="vertical", command=text.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        text.configure(yscrollcommand=scroll.set)
        text.insert("1.0", report)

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
