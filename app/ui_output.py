import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from app.context_generator import build_character_context, format_3r_context
from app.dnd3r import build_3r_tasks, empty_3r_data


class OutputUIMixin:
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
        panel = ttk.LabelFrame(parent, text="3R 人物卡")
        panel.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(9, weight=1)
        self.dnd3r_texts = {}
        specs = [
            ("职业", "classes", 3),
            ("专长", "feats", 4),
            ("魔法", "spells", 5),
            ("物品", "items", 5),
            ("技能", "skills", 5),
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
        ttk.Button(panel, text="重新计算人物卡", command=self.refresh_3r_task_card).grid(row=row, column=0, sticky="ew", pady=(8, 4))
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
        data = {
            key: [x.strip() for x in text.get("1.0", "end").splitlines() if x.strip()]
            for key, text in self.dnd3r_texts.items()
        }
        ch = self.get_character(self.current_output_character_id())
        if ch:
            data["wealth"] = ch.get("dnd3r", {}).get("wealth", 0)
            data["race"] = ch.get("dnd3r", {}).get("race", "")
            data["stats"] = ch.get("dnd3r", {}).get("stats", {})
        return data

    def empty_3r_data(self):
        return empty_3r_data()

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
        return build_3r_tasks(data, self.get_rule)

    def generate_context(self):
        raw = self.output_character_var.get()
        if not raw:
            return
        character_id = raw.split("|", 1)[0].strip()
        ch = self.get_character(character_id)
        if not ch:
            return
        self.output_text.delete("1.0", "end")
        self.output_text.insert("1.0", build_character_context(ch, self.data.get("entries", []), self.build_3r_tasks))
        self.load_3r_panel_for_selected()

    def format_3r_context(self, data):
        return format_3r_context(data, self.build_3r_tasks)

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
        try:
            Path(path).write_text(self.output_text.get("1.0", "end").strip(), encoding="utf-8")
        except OSError as exc:
            messagebox.showerror("导出失败", f"无法写入文件：\n{path}\n{exc}")
