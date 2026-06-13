import tkinter as tk
from tkinter import messagebox, ttk


class EntryUIMixin:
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
        form.rowconfigure(5, weight=1)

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
        ]
        self.entry_widgets = {}
        for row, (label, key) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            widget = ttk.Entry(form, textvariable=self.entry_vars[key])
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            self.entry_widgets[key] = widget
        self.bind_category_autocomplete(self.entry_widgets["category"])
        self.bind_reference_entry(self.entry_widgets["parent"])
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择父条目",
                self.entry_vars["parent"],
                kinds={"entries"},
                multi=False,
            ),
        ).grid(row=3, column=2, sticky="w", padx=(4, 0), pady=2)

        ttk.Label(form, text="内容").grid(row=5, column=0, sticky="nw", pady=2)
        self.entry_content = tk.Text(form, wrap="word", height=12)
        self.entry_content.grid(row=5, column=1, sticky="nsew", pady=2)

        ttk.Label(form, text="标签，逗号分隔").grid(row=6, column=0, sticky="w", pady=2)
        tag_entry = ttk.Entry(form, textvariable=self.entry_vars["tags"])
        tag_entry.grid(row=6, column=1, sticky="ew", pady=2)
        self.entry_widgets["tags"] = tag_entry

        ttk.Label(form, text="相关 ID，逗号分隔").grid(row=7, column=0, sticky="w", pady=2)
        related_entry = ttk.Entry(form, textvariable=self.entry_vars["related"])
        related_entry.grid(row=7, column=1, sticky="ew", pady=2)
        self.bind_reference_entry(related_entry)
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择相关引用",
                self.entry_vars["related"],
            ),
        ).grid(row=7, column=2, sticky="w", padx=(4, 0), pady=2)
        ttk.Button(form, text="保存条目", command=self.save_entry_form).grid(row=8, column=1, sticky="e", pady=(8, 0))

    def refresh_entries(self):
        self.refresh_tree(self.entry_tree, self.data.get("entries", []), self.entry_search_var.get())

    def on_entry_select(self, _event=None):
        selected = self.entry_tree.selection()
        if not selected:
            return
        entry = self.get_entry(selected[0])
        if entry:
            if not self.ensure_entry_selection_can_change(entry["id"]):
                return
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
        if not self.validate_before_save():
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
