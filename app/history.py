import copy


class HistoryMixin:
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
