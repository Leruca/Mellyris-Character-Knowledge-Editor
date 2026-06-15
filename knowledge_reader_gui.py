import tkinter as tk
from tkinter import messagebox, ttk

from app.app_actions import AppActionsMixin
from app.constants import (
    APP_TITLE,
    DATA_DIR,
)
from app.defaults import default_data, default_rules
from app.core_model import CoreModelMixin
from app.common_ui import CommonUIMixin
from app.dirty_guard import DirtyGuardMixin
from app.history import HistoryMixin
from app.reference_ui import ReferenceUIMixin
from app.storage import StorageMixin
from app.ui_entries import EntryUIMixin
from app.ui_characters import CharacterUIMixin
from app.ui_maps import MapUIMixin
from app.ui_combat import CombatUIMixin
from app.ui_output import OutputUIMixin
from app.ui_rules import RuleUIMixin
from app.ui_knowledge_selector import KnowledgeSelectorMixin
from app.widgets import HoverPreview


class KnowledgeApp(
    AppActionsMixin,
    EntryUIMixin,
    CharacterUIMixin,
    MapUIMixin,
    CombatUIMixin,
    OutputUIMixin,
    RuleUIMixin,
    KnowledgeSelectorMixin,
    ReferenceUIMixin,
    CommonUIMixin,
    DirtyGuardMixin,
    CoreModelMixin,
    HistoryMixin,
    StorageMixin,
    tk.Tk,
):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1180x760")
        self.minsize(980, 620)

        self.data_path = DATA_DIR
        try:
            self.data = self.load_data(self.data_path)
            self.rules_path = self.rules_path_for_data_path(self.data_path)
            self.rules_data = self.load_rules(self.rules_path)
            startup_error = None
        except Exception as exc:
            self.data = default_data()
            self.rules_data = default_rules()
            startup_error = str(exc)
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
        self.bind_tab_dirty_guard()
        self.bind_history_shortcuts()
        self.refresh_all()
        if startup_error:
            messagebox.showerror(
                "启动加载失败",
                f"默认知识库或规则文件加载失败，已临时使用内置示例数据。\n\n{startup_error}",
            )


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
        self.create_combat_tab()
        self.create_rule_tabs()
        self.create_output_tab()
        ttk.Label(self, textvariable=self.status_var, anchor="w", padding=(8, 4)).grid(row=2, column=0, sticky="ew")


    def refresh_all(self):
        self.refresh_entries()
        self.refresh_characters()
        self.refresh_maps()
        self.refresh_output_combo()
        self.path_label.configure(text=f"知识库：{self.data_path.resolve()}")


if __name__ == "__main__":
    app = KnowledgeApp()
    app.mainloop()
