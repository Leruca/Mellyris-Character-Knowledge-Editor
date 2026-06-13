import json
import tkinter as tk
from tkinter import messagebox, ttk

from app.money import coin_parts_from_copper, copper_from_coin_parts
from app.order_logic import assign_item_orders, move_value, sort_order_value
from app.text_utils import common_prefix
from app.tree_logic import (
    affected_by_category_prefix,
    apply_category_prefix as apply_category_prefix_data,
    category_child_path,
    category_sibling_path,
    effective_level as calculate_effective_level,
    is_descendant_or_self,
)


class CommonUIMixin:
    def create_money_fields(self, parent, vars_by_coin=None, rows=1):
        frame = ttk.Frame(parent)
        vars_by_coin = vars_by_coin or {
            "pp": tk.StringVar(value="0"),
            "gp": tk.StringVar(value="0"),
            "sp": tk.StringVar(value="0"),
            "cp": tk.StringVar(value="0"),
            "copper": tk.StringVar(value="0"),
        }
        validate_cmd = (self.register(self.validate_integer_input), "%P")
        labels = [("pp", "铂金币"), ("gp", "金币"), ("sp", "银币"), ("cp", "铜币"), ("copper", "铜币总值")]
        if rows == 3:
            layout = [
                [("pp", "铂金币"), ("gp", "金币")],
                [("sp", "银币"), ("cp", "铜币")],
                [("copper", "铜币总值")],
            ]
        else:
            layout = [labels]
        max_widgets = max(len(row) for row in layout)
        for col in range(max_widgets * 2):
            frame.columnconfigure(col, weight=1 if col % 2 == 1 else 0)
        for row_index, row_items in enumerate(layout):
            for index, (coin_key, coin_label) in enumerate(row_items):
                ttk.Label(frame, text=coin_label).grid(row=row_index, column=index * 2, sticky="w", padx=(0, 2), pady=1)
                entry = ttk.Entry(
                    frame,
                    textvariable=vars_by_coin[coin_key],
                    width=8,
                    validate="key",
                    validatecommand=validate_cmd,
                )
                entry.grid(row=row_index, column=index * 2 + 1, sticky="ew", padx=(0, 6), pady=1)
        self.bind_money_fields(vars_by_coin)
        return frame, vars_by_coin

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

    def set_money_fields(self, vars_by_coin, value):
        parts = coin_parts_from_copper(value)
        for coin_key, coin_value in parts.items():
            vars_by_coin[coin_key].set(str(coin_value))

    def read_money_fields(self, vars_by_coin):
        return copper_from_coin_parts(vars_by_coin)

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
            return (sort_order_value(item), self.effective_level(item, row_by_id), item.get("title", item.get("name", item.get("id"))))

        def insert_row(row, parent_node):
            prefix = "R" if row["id"].startswith("character.") else ("M" if row["id"].startswith("map.") else "L")
            level = int(row.get("level", 1) or 1) if prefix == "R" else self.effective_level(row, row_by_id)
            label = f"◆ {prefix}{level}  {row.get('title', row.get('name', row.get('id')))}"
            tag = "character_item" if row["id"].startswith("character.") else ("map_item" if row["id"].startswith("map.") else "entry_item")
            node = tree.insert(parent_node, "end", iid=row["id"], text=label, values=("item", row["id"]), tags=(tag,))
            for child in sorted(children.get(row["id"], []), key=sort_key):
                insert_row(child, node)

        sorted_roots = sorted(
            roots,
            key=lambda x: (
                x.get("category", ""),
                sort_key(x),
            ),
        )
        if use_categories:
            for path in sorted(self.category_paths_for_rows(visible)):
                parent = ""
                current = ""
                for part in [p for p in path.split("/") if p]:
                    current = f"{current}/{part}" if current else part
                    if current not in nodes:
                        nodes[current] = tree.insert(parent, "end", text=f"▸ {part}", open=True, values=("category", current), tags=("category",))
                    parent = nodes[current]
        for row in sorted_roots:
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
        rows = self.data.get("entries", []) + self.data.get("characters", []) + self.data.get("maps", [])
        return calculate_effective_level(row, rows=rows, row_by_id=row_by_id, seen=seen)

    def display_level(self, row):
        if row["id"].startswith("character."):
            return int(row.get("level", 1) or 1)
        return self.effective_level(row)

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
        tree.tag_configure("drop_before")
        tree.tag_configure("drop_inside", background="#D9EAF7")
        tree.tag_configure("drop_after")

    def category_paths_for_rows(self, rows):
        paths = set()
        for row in rows:
            category = row.get("category", "")
            parts = [p for p in category.split("/") if p]
            for index in range(1, len(parts) + 1):
                paths.add("/".join(parts[:index]))
        return paths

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
            rename_label = "重命名地图" if kind == "map" else "重命名条目/角色"
            child_label = "新建子地图" if kind == "map" else "添加子条目"
            sibling_label = "新建同级地图" if kind == "map" else "添加同级条目/角色"
            delete_label = "删除地图" if kind == "map" else "删除条目/角色"
            menu.add_command(label="上移", command=lambda: self.move_item_order(tree, node, kind, -1))
            menu.add_command(label="下移", command=lambda: self.move_item_order(tree, node, kind, 1))
            menu.add_separator()
            menu.add_command(label=rename_label, command=lambda: self.rename_item(node, kind))
            if kind in ("entry", "map"):
                menu.add_command(label=child_label, command=lambda: self.add_child_item(node, kind))
            menu.add_command(label=sibling_label, command=lambda: self.add_sibling_item(node, kind))
            menu.add_separator()
            menu.add_command(label=delete_label, command=lambda: self.delete_item_by_id(node, kind))
        else:
            top_label = "新建顶级地图" if kind == "map" else "添加顶级条目/角色"
            menu.add_command(label=top_label, command=lambda: self.add_top_item(kind))
            if kind != "map":
                menu.add_command(label="添加顶级分类", command=lambda: self.add_top_category(kind))
        menu.tk_popup(event.x_root, event.y_root)

    def tree_node_type(self, tree, node):
        if not node:
            return "blank"
        if self.lookup_id(node):
            return "item"
        return "category"

    def is_path_entry(self, item):
        return bool(item) and (item.get("type") == "path" or item.get("id", "").startswith("path."))

    def tree_item_is_path_entry(self, tree, node, kind):
        if kind != "entry" or self.tree_node_type(tree, node) != "item":
            return False
        return self.is_path_entry(self.lookup_id(node))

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
        category = category_child_path(base, name)
        self.add_placeholder_category_item(kind, category)

    def add_sibling_category(self, tree, node, kind):
        base = self.tree_category_path(tree, node)
        name = self.prompt_text("添加同级分类", "分类名", "新分类")
        if not name:
            return
        category = category_sibling_path(base, name)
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

    def item_sibling_group(self, item, kind):
        if kind in ("entry", "map"):
            return item.get("parent", "")
        return item.get("category", "")

    def move_item_order(self, tree, item_id, kind, direction):
        item = self.lookup_id(item_id)
        if not item:
            return
        group = self.item_sibling_group(item, kind)
        siblings = [
            row for row in self.rows_for_kind(kind)
            if self.item_sibling_group(row, kind) == group
        ]
        siblings = sorted(siblings, key=lambda x: (sort_order_value(x), self.display_level(x), x.get("title", x.get("name", x.get("id")))))
        ids = [row["id"] for row in siblings]
        moved_ids = move_value(ids, item_id, direction)
        by_id = {row["id"]: row for row in siblings}
        assign_item_orders([by_id[x] for x in moved_ids])
        self.save_data()
        self.refresh_for_kind(kind)
        if tree.exists(item_id):
            tree.selection_set(item_id)
            tree.see(item_id)
        self.status_var.set(f"已调整顺序：{item.get('title', item.get('name', item_id))}")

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
        affected = affected_by_category_prefix(self.rows_for_kind(kind), old_path)
        if not affected:
            return
        self.push_undo_state()
        self.apply_category_prefix(kind, old_path, new_path)
        self.save_data()
        self.refresh_for_kind(kind)
        self.status_var.set(f"分类已移动：{old_path} → {new_path}")

    def apply_category_prefix(self, kind, old_path, new_path):
        apply_category_prefix_data(self.rows_for_kind(kind), old_path, new_path)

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
        zone = self.valid_drop_zone(tree, self.drag_info.get("nodes", []), target, kind, event.y)
        self.drag_info["drop_zone"] = zone
        self.set_drag_target(tree, target, zone)

    def drop_zone(self, tree, target, y):
        if not target:
            return None
        bbox = tree.bbox(target)
        if not bbox:
            return "inside"
        top = bbox[1]
        height = max(1, bbox[3])
        offset = y - top
        if offset < height * 0.28:
            return "before"
        if offset > height * 0.72:
            return "after"
        return "inside"

    def set_drag_target(self, tree, target, zone="inside"):
        if self.drag_target and tree.exists(self.drag_target):
            tags = tuple(t for t in tree.item(self.drag_target, "tags") if t not in {"drop_target", "drop_before", "drop_inside", "drop_after"})
            tree.item(self.drag_target, tags=tags)
        self.hide_drop_indicator()
        self.drag_target = target
        if target and tree.exists(target) and zone:
            tags = tuple(tree.item(target, "tags"))
            tag = {"before": "drop_before", "inside": "drop_inside", "after": "drop_after"}.get(zone, "drop_inside")
            if tag not in tags:
                tree.item(target, tags=tags + (tag,))
            if zone in {"before", "after"}:
                self.show_drop_indicator(tree, target, zone)

    def clear_drag_target(self, tree):
        self.set_drag_target(tree, None)

    def show_drop_indicator(self, tree, target, zone):
        bbox = tree.bbox(target)
        if not bbox:
            return
        if getattr(self, "drop_indicator", None) is None or self.drop_indicator.master is not tree:
            self.drop_indicator = tk.Frame(tree, background="#C88700", height=3)
        y = bbox[1] if zone == "before" else bbox[1] + bbox[3] - 2
        self.drop_indicator.place(x=0, y=y, width=tree.winfo_width(), height=3)
        self.drop_indicator.lift()

    def hide_drop_indicator(self):
        indicator = getattr(self, "drop_indicator", None)
        if indicator is not None:
            indicator.place_forget()

    def finish_tree_drag(self, event, tree, kind):
        if not self.drag_info or self.drag_info.get("tree") is not tree:
            return
        source = self.drag_info["node"]
        sources = self.drag_info.get("nodes", [source])
        target = tree.identify_row(event.y)
        zone = self.valid_drop_zone(tree, sources, target, kind, event.y) or self.drag_info.get("drop_zone")
        self.drag_info = None
        self.clear_drag_target(tree)
        if not source or not target or source == target:
            return
        sources = self.normalize_drag_sources(tree, sources)
        if not sources:
            return
        if target in sources:
            return
        if not zone:
            return
        if zone in {"before", "after"}:
            self.reorder_drop_nodes(tree, sources, target, kind, zone)
            return
        source = sources[0]
        if len(sources) > 1:
            self.move_nodes(tree, sources, target, kind)
            return
        if self.tree_node_type(tree, source) == "category":
            self.move_category(tree, source, target, kind)
        elif self.tree_node_type(tree, source) == "item":
            self.move_item(tree, source, target, kind)

    def reorder_drop_nodes(self, tree, sources, target, kind, zone):
        sources = self.normalize_drag_sources(tree, sources)
        if not sources or not target:
            return
        target_type = self.tree_node_type(tree, target)
        source_type = self.tree_node_type(tree, sources[0])
        if any(self.tree_node_type(tree, node) != source_type for node in sources):
            self.status_var.set("不能混合排序分类和条目")
            return
        if source_type == "item" and target_type == "item":
            self.reorder_items(tree, sources, target, kind, zone)
        else:
            self.status_var.set("只有条目可以排序；分类目录不参与排序")

    def reorder_items(self, tree, sources, target, kind, zone):
        target_item = self.lookup_id(target)
        source_items = [self.lookup_id(node) for node in sources]
        if not target_item or any(item is None for item in source_items):
            return
        if kind == "entry":
            target_is_path = self.is_path_entry(target_item)
            if any(self.is_path_entry(item) != target_is_path for item in source_items):
                self.status_var.set("路径和条目之间不能相互排序")
                return
        group = self.item_sibling_group(target_item, kind)
        if any(self.item_sibling_group(item, kind) != group for item in source_items):
            self.status_var.set("只能在同级条目之间排序")
            return
        siblings = [
            row for row in self.rows_for_kind(kind)
            if self.item_sibling_group(row, kind) == group
        ]
        siblings = sorted(siblings, key=lambda x: (sort_order_value(x), self.display_level(x), x.get("title", x.get("name", x.get("id")))))
        source_ids = {item["id"] for item in source_items}
        ordered_ids = [item["id"] for item in siblings if item["id"] not in source_ids]
        if target not in ordered_ids:
            return
        insert_at = ordered_ids.index(target) + (1 if zone == "after" else 0)
        ordered_ids[insert_at:insert_at] = [item["id"] for item in siblings if item["id"] in source_ids]
        by_id = {item["id"]: item for item in siblings}
        assign_item_orders([by_id[item_id] for item_id in ordered_ids])
        self.save_data()
        self.refresh_for_kind(kind)
        for item_id in source_ids:
            if tree.exists(item_id):
                tree.selection_add(item_id)
        self.status_var.set("已调整条目顺序")

    def valid_drop_zone(self, tree, sources, target, kind, y):
        zone = self.drop_zone(tree, target, y)
        if not target or not zone:
            return zone
        if self.tree_node_type(tree, target) == "category":
            return "inside"
        sources = self.normalize_drag_sources(tree, sources)
        if any(self.tree_node_type(tree, node) == "category" for node in sources):
            return "inside"
        if kind == "entry" and self.tree_node_type(tree, target) == "item":
            source_path_flags = {
                self.tree_item_is_path_entry(tree, node, kind)
                for node in sources
                if self.tree_node_type(tree, node) == "item"
            }
            if len(source_path_flags) == 1:
                source_is_path = next(iter(source_path_flags))
                target_is_path = self.tree_item_is_path_entry(tree, target, kind)
                if source_is_path != target_is_path:
                    return "inside" if target_is_path and not source_is_path else None
        return zone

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
        if kind == "entry":
            source_is_path = self.is_path_entry(item)
            target_is_path = self.is_path_entry(target_item)
            if source_is_path and not target_is_path:
                self.status_var.set("路径不能挂载到普通条目下")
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
        return is_descendant_or_self(self.data.get(data_key, []), candidate_id, ancestor_id)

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
        return common_prefix(values)

    def set_text(self, name, value):
        text = self.character_texts[name]
        text.delete("1.0", "end")
        text.insert("1.0", value)
