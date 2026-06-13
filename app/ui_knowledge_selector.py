import json
import tkinter as tk
from tkinter import ttk

from app.constants import RULE_TYPES


class KnowledgeSelectorMixin:
    def open_reference_selector(self, title, get_ids, set_ids, candidates_func, multi=True, per_item_label=None, per_item_defaults=None):
        dialog = tk.Toplevel(self)
        dialog.title(title)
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
        columns = ("value", "id", "category") if per_item_label else ("id", "category")
        tree = ttk.Treeview(body, columns=columns, show="tree headings", selectmode="browse")
        tree.heading("#0", text="引用")
        if per_item_label:
            tree.heading("value", text=per_item_label)
            tree.column("value", width=70, stretch=False, anchor="center")
        tree.heading("id", text="ID")
        tree.heading("category", text="分类")
        tree.column("#0", width=240, stretch=True)
        tree.column("id", width=240, stretch=True)
        tree.column("category", width=180, stretch=True)
        tree.grid(row=0, column=0, sticky="nsew")
        tree.tag_configure("selector_category", foreground="#555555")
        tree.tag_configure("selector_checked", foreground="#0B5394")
        tree.tag_configure("selector_unchecked", foreground="#666666")
        scroll = ttk.Scrollbar(body, orient="vertical", command=tree.yview)
        scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=scroll.set)

        selected_ids = set(get_ids())
        per_item_defaults = dict(per_item_defaults or {})
        per_item_values = {item_id: str(value) for item_id, value in per_item_defaults.items()}
        editor = {"entry": None, "item_id": None}

        def item_label(item):
            return item.get("title", item.get("name", item.get("id", "")))

        def item_category(item):
            if item.get("id", "").startswith("map."):
                return "地图"
            if item.get("id", "").startswith("character."):
                return item.get("category", "角色")
            if item.get("id", "").startswith("knowledge."):
                return item.get("category", "知识")
            rule_type = item.get("type", "")
            label = RULE_TYPES.get(rule_type, {}).get("label", rule_type or "规则")
            return item.get("category", label)

        def item_group(item):
            if item.get("id", "").startswith("knowledge."):
                return "知识条目"
            if item.get("id", "").startswith("character."):
                return "角色"
            if item.get("id", "").startswith("map."):
                return "地图"
            rule_type = item.get("type", "")
            return RULE_TYPES.get(rule_type, {}).get("label", "规则")

        def is_map_tree_mode(candidates):
            return (
                not per_item_label
                and candidates
                and all(item.get("id", "").startswith("map.") for item in candidates)
            )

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
                        values = ("", "", current) if per_item_label else ("", current)
                        category_nodes[iid] = tree.insert(
                            parent,
                            "end",
                            iid=iid,
                            text=f"▸ {part}",
                            values=values,
                            open=True,
                            tags=("selector_category",),
                        )
                    parent = iid
                return parent

            candidates = candidates_func()
            if is_map_tree_mode(candidates):
                self.populate_reference_map_tree(tree, candidates, query, selected_ids)
                self.restore_tree_open_state(tree, open_state)
                return
            candidates = sorted(candidates, key=lambda x: (item_group(x), item_category(x), item_label(x), x.get("id", "")))
            for item in candidates:
                blob = json.dumps(item, ensure_ascii=False).lower()
                if query and query not in blob:
                    continue
                item_id = item.get("id", "")
                category = item_category(item)
                parent = ensure_category(f"{item_group(item)}/{category}")
                checked = item_id in selected_ids
                mark = "✓" if checked else "☐"
                tag = "selector_checked" if checked else "selector_unchecked"
                if per_item_label:
                    item_value = per_item_values.get(item_id, "1") if checked else ""
                    values = (item_value, item_id, category)
                else:
                    values = (item_id, category)
                tree.insert(parent, "end", iid=item_id, text=f"{mark} {item_label(item)}", values=values, tags=(tag,))
            self.restore_tree_open_state(tree, open_state)

        def toggle_checked(event):
            close_value_editor()
            if per_item_label and tree.identify_column(event.x) == "#1":
                return
            node = tree.identify_row(event.y)
            if not node or not self.lookup_id(node):
                return
            if multi:
                if node in selected_ids:
                    selected_ids.remove(node)
                else:
                    selected_ids.add(node)
                    per_item_values.setdefault(node, "1")
            else:
                selected_ids.clear()
                selected_ids.add(node)
                per_item_values.setdefault(node, "1")
            refresh_list()
            if tree.exists(node):
                tree.see(node)
            return "break"

        def ordered_ids():
            visible_order = []

            def walk(node):
                if self.lookup_id(node) and node in selected_ids:
                    visible_order.append(node)
                for child in tree.get_children(node):
                    walk(child)

            for root in tree.get_children():
                walk(root)
            hidden = [item_id for item_id in selected_ids if item_id not in visible_order and self.lookup_id(item_id)]
            return visible_order + sorted(hidden)

        def write_ids():
            close_value_editor()
            ids = ordered_ids()
            extras = {item_id: per_item_values.get(item_id, "1") or "1" for item_id in ids}
            set_ids(ids, extras)
            dialog.destroy()

        def close_value_editor():
            entry = editor.get("entry")
            item_id = editor.get("item_id")
            if entry is not None and item_id:
                value = entry.get().strip()
                per_item_values[item_id] = value if value.isdigit() and value else "1"
                entry.destroy()
            editor["entry"] = None
            editor["item_id"] = None

        def validate_digits(value):
            return value == "" or value.isdigit()

        validate_cmd = (dialog.register(validate_digits), "%P")

        def edit_item_value(event):
            if not per_item_label:
                return
            region = tree.identify("region", event.x, event.y)
            column = tree.identify_column(event.x)
            node = tree.identify_row(event.y)
            if region != "cell" or column != "#1" or node not in selected_ids:
                return
            close_value_editor()
            bbox = tree.bbox(node, column)
            if not bbox:
                return "break"
            x, y, width, height = bbox
            value_var = tk.StringVar(value=per_item_values.get(node, "1"))
            entry = ttk.Entry(tree, textvariable=value_var, validate="key", validatecommand=validate_cmd)
            entry.place(x=x, y=y, width=width, height=height)
            entry.focus_set()
            entry.select_range(0, "end")
            editor["entry"] = entry
            editor["item_id"] = node
            entry.bind("<Return>", lambda _event: (close_value_editor(), refresh_list(), "break")[-1])
            entry.bind("<FocusOut>", lambda _event: (close_value_editor(), refresh_list()))
            return "break"

        buttons = ttk.Frame(dialog, padding=(8, 4, 8, 8))
        buttons.grid(row=2, column=0, sticky="ew")
        ttk.Label(buttons, text="点击勾选引用").pack(side="left", padx=3)
        if per_item_label:
            ttk.Label(buttons, text=f"双击 {per_item_label} 列可编辑，只能输入数字").pack(side="left", padx=(12, 3))
        ttk.Button(buttons, text="应用", command=write_ids).pack(side="right", padx=3)
        ttk.Button(buttons, text="取消", command=dialog.destroy).pack(side="right", padx=3)

        def handle_double_click(event):
            if per_item_label and tree.identify_column(event.x) == "#1":
                return edit_item_value(event)
            return toggle_checked(event)

        tree.bind("<Button-1>", toggle_checked)
        tree.bind("<Double-Button-1>", handle_double_click)
        search_var.trace_add("write", refresh_list)
        refresh_list()
        search_entry.focus_set()

    def populate_reference_map_tree(self, tree, maps, query, selected_ids):
        map_by_id = {item.get("id"): item for item in maps if item.get("id")}
        visible = []
        for item in maps:
            blob = json.dumps(item, ensure_ascii=False).lower()
            if query and query not in blob:
                continue
            visible.append(item)
        visible_ids = {item["id"] for item in visible}
        ancestor_ids = set()
        for item in visible:
            parent_id = item.get("parent", "")
            while parent_id and parent_id in map_by_id and parent_id not in ancestor_ids:
                ancestor_ids.add(parent_id)
                parent_id = map_by_id[parent_id].get("parent", "")
        display_ids = visible_ids | ancestor_ids
        children = {}
        roots = []
        for item_id in display_ids:
            item = map_by_id.get(item_id)
            if not item:
                continue
            parent_id = item.get("parent", "")
            if parent_id and parent_id in display_ids:
                children.setdefault(parent_id, []).append(item)
            else:
                roots.append(item)

        def sort_key(item):
            return (self.display_level(item), item.get("name", item.get("id", "")))

        def insert_item(item, parent_node=""):
            item_id = item["id"]
            checked = item_id in selected_ids
            mark = "✓" if checked else "☐"
            level = self.effective_level(item, map_by_id)
            tree.insert(
                parent_node,
                "end",
                iid=item_id,
                text=f"{mark} M{level} {item.get('name', item_id)}",
                values=(item_id, item.get("parent", "")),
                open=True,
                tags=("selector_checked" if checked else "selector_unchecked",),
            )
            for child in sorted(children.get(item_id, []), key=sort_key):
                insert_item(child, item_id)

        for item in sorted(roots, key=sort_key):
            insert_item(item)

    def reference_candidates(self, kinds=None, rule_types=None):
        kinds = set(kinds or [])
        rule_types = set(rule_types or [])
        candidates = []
        if not kinds or "entries" in kinds:
            candidates.extend(self.data.get("entries", []))
        if not kinds or "characters" in kinds:
            candidates.extend(self.data.get("characters", []))
        if not kinds or "maps" in kinds:
            candidates.extend(self.data.get("maps", []))
        for rule in self.rules_data.get("rules", []):
            if (not kinds or "rules" in kinds) and (not rule_types or rule.get("type") in rule_types):
                candidates.append(rule)
        return candidates

    def select_entry_references(self, title, var, kinds=None, rule_types=None, multi=True):
        def get_ids():
            return self.split_list(var.get()) if multi else ([var.get().strip()] if var.get().strip() else [])

        def set_ids(ids, _extras=None):
            var.set(", ".join(ids) if multi else (ids[0] if ids else ""))

        self.open_reference_selector(
            title,
            get_ids,
            set_ids,
            lambda: self.reference_candidates(kinds=kinds, rule_types=rule_types),
            multi=multi,
        )

    def select_text_references(self, title, text, kinds=None, rule_types=None, line_formatter=None, per_item_label=None, default_value="1"):
        existing_lines = {}
        existing_values = {}

        def get_ids():
            ids = []
            for line in text.get("1.0", "end").splitlines():
                line = line.strip()
                if line:
                    parts = line.split()
                    item_id = parts[0]
                    ids.append(item_id)
                    existing_lines[item_id] = line
                    if len(parts) >= 2:
                        existing_values[item_id] = parts[-1]
            return ids

        def set_ids(ids, extras=None):
            extras = extras or {}
            lines = []
            for item_id in ids:
                if line_formatter:
                    try:
                        lines.append(line_formatter(item_id, existing_lines.get(item_id), extras.get(item_id, default_value)))
                    except TypeError:
                        try:
                            lines.append(line_formatter(item_id, existing_lines.get(item_id)))
                        except TypeError:
                            lines.append(line_formatter(item_id))
                else:
                    lines.append(existing_lines.get(item_id, item_id))
            text.delete("1.0", "end")
            text.insert("1.0", "\n".join(lines))

        self.open_reference_selector(
            title,
            get_ids,
            set_ids,
            lambda: self.reference_candidates(kinds=kinds, rule_types=rule_types),
            multi=True,
            per_item_label=per_item_label,
            per_item_defaults={**{item_id: default_value for item_id in get_ids()}, **existing_values},
        )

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
