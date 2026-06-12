import json
import tkinter as tk
from tkinter import ttk


class KnowledgeSelectorMixin:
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
