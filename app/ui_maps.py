import tkinter as tk
from tkinter import messagebox, ttk


class MapUIMixin:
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
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择父地图",
                self.map_vars["parent"],
                kinds={"maps"},
                multi=False,
            ),
        ).grid(row=2, column=2, sticky="w", padx=(4, 0), pady=2)

        ttk.Label(form, text="描述").grid(row=4, column=0, sticky="nw", pady=2)
        self.map_description = tk.Text(form, wrap="word", height=12)
        self.map_description.grid(row=4, column=1, sticky="nsew", pady=2)
        ttk.Label(form, text="关联角色 ID，逗号分隔").grid(row=5, column=0, sticky="w", pady=2)
        related_entry = ttk.Entry(form, textvariable=self.map_vars["relatedCharacters"])
        related_entry.grid(row=5, column=1, sticky="ew", pady=2)
        self.bind_reference_entry(related_entry)
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择关联角色",
                self.map_vars["relatedCharacters"],
                kinds={"characters"},
            ),
        ).grid(row=5, column=2, sticky="w", padx=(4, 0), pady=2)
        ttk.Button(form, text="保存地图", command=self.save_map_form).grid(row=6, column=1, sticky="e", pady=(8, 0))

    def refresh_maps(self):
        self.refresh_tree(self.map_tree, self.data.get("maps", []), self.map_search_var.get(), use_categories=False)

    def on_map_select(self, _event=None):
        selected = self.map_tree.selection()
        if not selected:
            return
        item = self.get_map(selected[0])
        if item:
            if not self.ensure_map_selection_can_change(item["id"]):
                return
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
        self.sync_map_location_links(map_id, existing.get("relatedCharacters", []))
        self.selected_map_id = map_id
        return map_id

    def save_map_form(self):
        map_id = self.sync_map_form()
        if not map_id:
            return
        if not self.validate_before_save():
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
