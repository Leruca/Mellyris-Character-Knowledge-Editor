import json
from tkinter import messagebox

from app.constants import RULE_TYPES
from app.grid_map import normalize_grid_data


class DirtyGuardMixin:
    def bind_tab_dirty_guard(self):
        self._last_tab_index = self.tabs.index(self.tabs.select())
        self._handling_tab_change = False
        self._handling_tree_selection = False
        self._selection_confirming = None
        self.tabs.bind("<<NotebookTabChanged>>", self.on_tab_changed, add="+")

    def on_tab_changed(self, _event=None):
        if self._handling_tab_change:
            return
        current_index = self.tabs.index(self.tabs.select())
        previous_index = getattr(self, "_last_tab_index", current_index)
        if current_index == previous_index:
            return
        self._handling_tab_change = True
        try:
            if not self.confirm_leave_tab(previous_index):
                self.tabs.select(previous_index)
                return
            self._last_tab_index = current_index
        finally:
            self._handling_tab_change = False

    def confirm_leave_tab(self, tab_index):
        if not self.is_tab_dirty(tab_index):
            return True
        answer = messagebox.askyesnocancel(
            "Unsaved edits",
            "The current page has unsaved edits. Save before leaving?",
        )
        if answer is None:
            return False
        if answer:
            return self.save_tab_form(tab_index)
        self.reload_tab_form(tab_index)
        return True

    def confirm_leave_selection(self, tab_index):
        return self.confirm_leave_tab(tab_index)

    def select_tree_node_safely(self, tree, item_id):
        if not item_id or not tree.exists(item_id):
            return
        self._handling_tree_selection = True
        tree.selection_set(item_id)
        tree.see(item_id)

        def clear_selection_guard():
            self._handling_tree_selection = False

        self.after_idle(clear_selection_guard)

    def ensure_entry_selection_can_change(self, new_id):
        old_id = getattr(self, "selected_entry_id", None)
        if not self.begin_selection_confirm("entry", old_id, new_id):
            return False
        try:
            if not old_id or old_id == new_id:
                return True
            if self.confirm_leave_selection(0):
                return True
            self.select_tree_node_safely(self.entry_tree, old_id)
            return False
        finally:
            self.end_selection_confirm()

    def ensure_character_selection_can_change(self, new_id):
        old_id = getattr(self, "selected_character_id", None)
        if not self.begin_selection_confirm("character", old_id, new_id):
            return False
        try:
            if not old_id or old_id == new_id:
                return True
            if self.confirm_leave_selection(1):
                return True
            self.select_tree_node_safely(self.character_tree, old_id)
            return False
        finally:
            self.end_selection_confirm()

    def ensure_map_selection_can_change(self, new_id):
        old_id = getattr(self, "selected_map_id", None)
        if not self.begin_selection_confirm("map", old_id, new_id):
            return False
        try:
            if not old_id or old_id == new_id:
                return True
            if self.confirm_leave_selection(2):
                return True
            self.select_tree_node_safely(self.map_tree, old_id)
            return False
        finally:
            self.end_selection_confirm()

    def ensure_rule_selection_can_change(self, rule_type, new_id):
        old_id = self.selected_rule_ids.get(rule_type)
        if not self.begin_selection_confirm(f"rule:{rule_type}", old_id, new_id):
            return False
        try:
            if not old_id or old_id == new_id:
                return True
            tab_index = self.rule_tab_index(rule_type)
            if self.confirm_leave_selection(tab_index):
                return True
            self.select_tree_node_safely(self.rule_trees[rule_type], old_id)
            return False
        finally:
            self.end_selection_confirm()

    def begin_selection_confirm(self, kind, old_id, new_id):
        if getattr(self, "_handling_tree_selection", False):
            return False
        request = (kind, old_id, new_id)
        if self._selection_confirming == request:
            return False
        self._selection_confirming = request
        return True

    def end_selection_confirm(self):
        self._selection_confirming = None

    def is_tab_dirty(self, tab_index):
        current = self.tab_form_snapshot(tab_index)
        saved = self.tab_saved_snapshot(tab_index)
        if current is None or saved is None:
            return False
        return self.canonical_snapshot(current) != self.canonical_snapshot(saved)

    def canonical_snapshot(self, value):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    def tab_form_snapshot(self, tab_index):
        if tab_index == 0:
            return self.entry_form_snapshot()
        if tab_index == 1:
            return self.character_form_snapshot()
        if tab_index == 2:
            return self.map_form_snapshot()
        rule_type = self.rule_type_for_tab(tab_index)
        if rule_type:
            try:
                return self.rule_form_snapshot(rule_type)
            except ValueError:
                return {"__invalid_rule_form__": True}
        return None

    def tab_saved_snapshot(self, tab_index):
        if tab_index == 0:
            item = self.get_entry(self.selected_entry_id) if self.selected_entry_id else None
            return self.entry_item_snapshot(item) if item else None
        if tab_index == 1:
            item = self.get_character(self.selected_character_id) if self.selected_character_id else None
            return self.character_item_snapshot(item) if item else None
        if tab_index == 2:
            item = self.get_map(self.selected_map_id) if self.selected_map_id else None
            return self.map_item_snapshot(item) if item else None
        rule_type = self.rule_type_for_tab(tab_index)
        if rule_type:
            rule_id = self.selected_rule_ids.get(rule_type)
            item = self.get_rule(rule_id) if rule_id else None
            return self.rule_item_snapshot(rule_type, item) if item else None
        return None

    def rule_type_for_tab(self, tab_index):
        rule_types = list(RULE_TYPES)
        rule_start = 4
        rule_end = rule_start + len(rule_types)
        if rule_start <= tab_index < rule_end:
            return rule_types[tab_index - rule_start]
        return None

    def rule_tab_index(self, rule_type):
        return 4 + list(RULE_TYPES).index(rule_type)

    def save_tab_form(self, tab_index):
        if tab_index == 0:
            self.save_entry_form()
        elif tab_index == 1:
            self.save_character_form()
        elif tab_index == 2:
            self.save_map_form()
        else:
            rule_type = self.rule_type_for_tab(tab_index)
            if rule_type:
                self.save_rule_form(rule_type)
        return not self.is_tab_dirty(tab_index)

    def reload_tab_form(self, tab_index):
        if tab_index == 0 and self.selected_entry_id:
            item = self.get_entry(self.selected_entry_id)
            if item:
                self.load_entry_form(item)
        elif tab_index == 1 and self.selected_character_id:
            item = self.get_character(self.selected_character_id)
            if item:
                self.load_character_form(item)
        elif tab_index == 2 and self.selected_map_id:
            item = self.get_map(self.selected_map_id)
            if item:
                self.load_map_form(item)
        else:
            rule_type = self.rule_type_for_tab(tab_index)
            if rule_type:
                rule_id = self.selected_rule_ids.get(rule_type)
                item = self.get_rule(rule_id) if rule_id else None
                if item:
                    self.load_rule_form(rule_type, item)

    def entry_form_snapshot(self):
        if not getattr(self, "selected_entry_id", None):
            return None
        parent_id = self.entry_vars["parent"].get().strip()
        try:
            level = self.level_from_parent(parent_id, fallback=self.entry_vars["level"].get().strip() or "1")
        except ValueError:
            level = self.entry_vars["level"].get().strip()
        return {
            "id": self.entry_vars["id"].get().strip(),
            "title": self.entry_vars["title"].get().strip() or self.entry_vars["id"].get().strip(),
            "category": self.entry_vars["category"].get().strip() or "Uncategorized",
            "parent": parent_id,
            "level": level,
            "content": self.entry_content.get("1.0", "end").strip(),
            "tags": self.split_list(self.entry_vars["tags"].get()),
            "related": self.split_list(self.entry_vars["related"].get()),
        }

    def entry_item_snapshot(self, item):
        return {
            "id": item.get("id", ""),
            "title": item.get("title", ""),
            "category": item.get("category", ""),
            "parent": item.get("parent", ""),
            "level": item.get("level", 1),
            "content": item.get("content", ""),
            "tags": item.get("tags", []),
            "related": item.get("related", []),
        }

    def character_form_snapshot(self):
        if not getattr(self, "selected_character_id", None):
            return None
        try:
            extra = json.loads(self.character_texts["character_extra_json"].get("1.0", "end").strip() or "{}")
        except json.JSONDecodeError:
            extra = {"__invalid_extra_json__": self.character_texts["character_extra_json"].get("1.0", "end").strip()}
        if not isinstance(extra, dict):
            extra = {"__invalid_extra_json__": extra}
        for key in {
            "id",
            "name",
            "category",
            "level",
            "location",
            "parent",
            "age",
            "gender",
            "species",
            "description",
            "bodyDescription",
            "clothingDescription",
            "personalityDescription",
            "personalHistory",
            "speechStyle",
            "knows",
            "unknown",
            "misunderstandings",
            "dnd3r",
        }:
            extra.pop(key, None)
        try:
            level = int(self.character_vars["level"].get().strip() or "1")
        except ValueError:
            level = self.character_vars["level"].get().strip()
        snapshot = {
            "id": self.character_vars["id"].get().strip(),
            "name": self.character_vars["name"].get().strip() or self.character_vars["id"].get().strip(),
            "category": self.character_vars["category"].get().strip() or "Uncategorized",
            "level": level,
            "location": self.character_vars["location"].get().strip(),
            "age": self.character_vars["age"].get().strip(),
            "gender": self.character_vars["gender"].get().strip(),
            "species": self.character_vars["species"].get().strip(),
            "bodyDescription": self.character_texts["character_body"].get("1.0", "end").strip(),
            "clothingDescription": self.character_texts["character_clothing"].get("1.0", "end").strip(),
            "personalityDescription": self.character_texts["character_personality"].get("1.0", "end").strip(),
            "personalHistory": self.character_texts["character_history"].get("1.0", "end").strip(),
            "speechStyle": self.character_texts["character_speech"].get("1.0", "end").strip(),
            "knows": self.lines("character_knows"),
            "unknown": self.lines("character_unknown"),
            "misunderstandings": self.lines("character_misunderstandings"),
            "dnd3r": self.read_character_dnd_panel(),
        }
        snapshot.update(extra)
        return snapshot

    def character_item_snapshot(self, item):
        dnd3r = self.empty_3r_data()
        dnd3r.update(item.get("dnd3r", {}))
        snapshot = {
            "id": item.get("id", ""),
            "name": item.get("name", ""),
            "category": item.get("category", ""),
            "level": item.get("level", 1),
            "location": item.get("location", ""),
            "age": item.get("age", ""),
            "gender": item.get("gender", ""),
            "species": item.get("species", ""),
            "bodyDescription": item.get("bodyDescription", ""),
            "clothingDescription": item.get("clothingDescription", ""),
            "personalityDescription": item.get("personalityDescription", item.get("description", "")),
            "personalHistory": item.get("personalHistory", ""),
            "speechStyle": item.get("speechStyle", ""),
            "knows": item.get("knows", []),
            "unknown": item.get("unknown", []),
            "misunderstandings": item.get("misunderstandings", []),
            "dnd3r": dnd3r,
        }
        for key, value in item.items():
            if key not in snapshot and key not in {"parent", "description"}:
                snapshot[key] = value
        return snapshot

    def map_form_snapshot(self):
        if not getattr(self, "selected_map_id", None):
            return None
        parent_id = self.map_vars["parent"].get().strip()
        try:
            level = self.map_level_from_parent(parent_id, fallback=self.map_vars["level"].get().strip() or "1")
        except ValueError:
            level = self.map_vars["level"].get().strip()
        return {
            "id": self.map_vars["id"].get().strip(),
            "name": self.map_vars["name"].get().strip() or self.map_vars["id"].get().strip(),
            "category": "",
            "parent": parent_id,
            "level": level,
            "description": self.map_description.get("1.0", "end").strip(),
            "relatedCharacters": self.split_list(self.map_vars["relatedCharacters"].get()),
            "grid": normalize_grid_data(getattr(self, "current_map_grid", {})),
        }

    def map_item_snapshot(self, item):
        return {
            "id": item.get("id", ""),
            "name": item.get("name", ""),
            "category": "",
            "parent": item.get("parent", ""),
            "level": item.get("level", 1),
            "description": item.get("description", ""),
            "relatedCharacters": item.get("relatedCharacters", []),
            "grid": normalize_grid_data(item.get("grid", {})),
        }

    def rule_form_snapshot(self, rule_type):
        if not self.selected_rule_ids.get(rule_type):
            return None
        return self.read_rule_form(rule_type)

    def rule_item_snapshot(self, rule_type, item):
        keys = ["id"] + [key for key, _label, _kind in RULE_TYPES[rule_type]["fields"]]
        data = {key: item.get(key, "") for key in keys}
        if not isinstance(data.get("rules"), dict):
            data["rules"] = {}
        data["type"] = rule_type
        return data
