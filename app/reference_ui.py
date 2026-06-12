from tkinter import messagebox

from app.constants import RULE_TYPES
from app.references import lookup_item, preview_text as build_preview_text, reference_replacement
from app.text_utils import split_list, token_at_offset


class ReferenceUIMixin:
    def bind_reference_entry(self, widget, candidates_func=None):
        widget.bind("<Motion>", lambda event, w=widget: self.preview_reference_from_entry(event, w))
        widget.bind("<Leave>", lambda _event: self.preview.hide())
        widget.bind("<Control-Button-1>", lambda event, w=widget: self.jump_reference_from_entry(event, w))
        widget.bind("<Double-Button-1>", lambda event, w=widget: self.jump_reference_from_entry(event, w))
        widget.bind("<Tab>", lambda event, w=widget, c=candidates_func: self.autocomplete_reference_entry(w, c))

    def bind_reference_text(self, widget):
        widget.bind("<Motion>", lambda event, w=widget: self.preview_reference_from_text(event, w))
        widget.bind("<Leave>", lambda _event: self.preview.hide())
        widget.bind("<Control-Button-1>", lambda event, w=widget: self.jump_reference_from_text(event, w))
        widget.bind("<Double-Button-1>", lambda event, w=widget: self.jump_reference_from_text(event, w))
        widget.bind("<Tab>", lambda event, w=widget: self.autocomplete_reference_text(w))

    def token_at_entry(self, widget, x):
        text = widget.get()
        index = widget.index(f"@{x}")
        return self.token_at_offset(text, index)

    def token_at_text(self, widget, x, y):
        index = widget.index(f"@{x},{y}")
        line_start = f"{index} linestart"
        line_end = f"{index} lineend"
        line = widget.get(line_start, line_end)
        col = int(index.split(".")[1])
        token, start, end = self.token_at_offset(line, col)
        if not token:
            return "", None, None
        line_no = index.split(".")[0]
        return token, f"{line_no}.{start}", f"{line_no}.{end}"

    def token_at_offset(self, text, offset):
        return token_at_offset(text, offset)

    def preview_reference_from_entry(self, event, widget):
        token, _start, _end = self.token_at_entry(widget, event.x)
        self.preview_reference(token, event.x_root, event.y_root)

    def preview_reference_from_text(self, event, widget):
        token, _start, _end = self.token_at_text(widget, event.x, event.y)
        self.preview_reference(token, event.x_root, event.y_root)

    def preview_reference(self, token, x, y):
        item = self.lookup_id(token)
        if not item:
            self.preview.hide()
            return
        self.preview.show(x, y, token, self.preview_text(token, item))

    def jump_reference_from_entry(self, event, widget):
        token, _start, _end = self.token_at_entry(widget, event.x)
        self.jump_to_id(token)
        return "break"

    def jump_reference_from_text(self, event, widget):
        token, _start, _end = self.token_at_text(widget, event.x, event.y)
        self.jump_to_id(token)
        return "break"

    def autocomplete_reference_entry(self, widget, candidates_func=None):
        token, start, end = self.token_at_offset(widget.get(), widget.index("insert"))
        return self.replace_reference_token(widget, token, start, end, is_text=False, candidates_func=candidates_func)

    def autocomplete_reference_text(self, widget):
        index = widget.index("insert")
        line = widget.get(f"{index} linestart", f"{index} lineend")
        col = int(index.split(".")[1])
        token, start, end = self.token_at_offset(line, col)
        line_no = index.split(".")[0]
        return self.replace_reference_token(widget, token, f"{line_no}.{start}", f"{line_no}.{end}", is_text=True)

    def replace_reference_token(self, widget, token, start, end, is_text, candidates_func=None):
        ids = candidates_func() if candidates_func else self.all_ids()
        replacement, candidates = reference_replacement(ids, token)
        if not candidates:
            return "break"
        if len(candidates) > 1 and replacement == token:
            messagebox.showinfo("ID 候选", "\n".join(candidates[:30]))
            return "break"
        if is_text:
            widget.delete(start, end)
            widget.insert(start, replacement)
        else:
            current = widget.get()
            widget.delete(0, "end")
            widget.insert(0, current[:start] + replacement + current[end:])
            widget.icursor(start + len(replacement))
        return "break"

    def lookup_id(self, item_id):
        return lookup_item(self.data, self.rules_data, item_id)

    def preview_text(self, item_id, item):
        return build_preview_text(item_id, item)

    def jump_to_id(self, item_id):
        if self.get_entry(item_id):
            self.tabs.select(0)
            self.refresh_entries()
            self.entry_tree.selection_set(item_id)
            self.entry_tree.see(item_id)
            self.selected_entry_id = item_id
            self.load_entry_form(self.get_entry(item_id))
            return
        if self.get_character(item_id):
            self.tabs.select(1)
            self.refresh_characters()
            self.character_tree.selection_set(item_id)
            self.character_tree.see(item_id)
            self.selected_character_id = item_id
            self.load_character_form(self.get_character(item_id))
            return
        if self.get_map(item_id):
            self.tabs.select(2)
            self.refresh_maps()
            self.map_tree.selection_set(item_id)
            self.map_tree.see(item_id)
            self.selected_map_id = item_id
            self.load_map_form(self.get_map(item_id))
            return
        rule = self.get_rule(item_id)
        if rule:
            rule_type = rule.get("type")
            if rule_type in self.rule_trees:
                tab_index = 3 + list(RULE_TYPES.keys()).index(rule_type)
                self.tabs.select(tab_index)
                self.refresh_rule_tree(rule_type)
                self.rule_trees[rule_type].selection_set(item_id)
                self.rule_trees[rule_type].see(item_id)
                self.selected_rule_ids[rule_type] = item_id
                self.load_rule_form(rule_type, rule)

    def split_list(self, value):
        return split_list(value)
