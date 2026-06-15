from pathlib import Path
from tkinter import filedialog, messagebox

from app.validators import build_save_validation_report, build_validation_report, validate_workspace, validate_workspace_for_save


class AppActionsMixin:
    def saved_target_name(self, item_id=None):
        if item_id:
            return f"{self.safe_filename(item_id)}.json"
        path = Path(self.data_path)
        if path.suffix.lower() == ".json":
            return path.name
        return path.name or str(path)

    def show_save_success(self, item_id=None):
        messagebox.showinfo("保存成功", f"{self.saved_target_name(item_id)} 文件已更新！")

    def show_save_all_success(self, saved_files):
        if not saved_files:
            messagebox.showinfo("全部保存成功", "没有需要保存的文件\n共 0 个文件")
            return
        names = [Path(path).name for path in saved_files]
        shown = names[:10]
        extra_count = max(0, len(names) - len(shown))
        if extra_count:
            shown.append(f"... 省略 {extra_count} 个文件")
        message = "\n".join(shown + [f"共 {len(names)} 个文件"])
        messagebox.showinfo("全部保存成功", message)

    def open_file(self):
        path = filedialog.askopenfilename(
            title="导入旧版单文件知识库 JSON",
            filetypes=[("JSON", "*.json"), ("All files", "*.*")],
        )
        if not path:
            return
        old_data_path = self.data_path
        try:
            self.data_path = Path(path)
            self.data = self.load_data(self.data_path)
        except Exception as exc:
            self.data_path = old_data_path
            messagebox.showerror("打开失败", str(exc))
            return
        self.clear_history()
        self.refresh_all()

    def open_folder(self):
        path = filedialog.askdirectory(title="打开知识库文件夹")
        if not path:
            return
        old_data_path = self.data_path
        old_rules_path = self.rules_path
        try:
            self.data_path = Path(path)
            self.rules_path = self.rules_path_for_data_path(self.data_path)
            self.data = self.load_data(self.data_path)
            self.rules_data = self.load_rules(self.rules_path)
        except Exception as exc:
            self.data_path = old_data_path
            self.rules_path = old_rules_path
            messagebox.showerror("打开失败", str(exc))
            return
        self.clear_history()
        self.refresh_all()

    def save_current(self):
        if not self.sync_current_form():
            return
        if not self.validate_before_save():
            return
        try:
            saved_files = self.save_workspace(only_changed=True)
        except Exception as exc:
            messagebox.showerror("保存失败", str(exc))
            return
        self.show_save_all_success(saved_files)

    def sync_current_form(self):
        current_tab = self.tabs.index(self.tabs.select())
        if current_tab == 0 and self.selected_entry_id:
            return self.sync_entry_form() is not None
        if current_tab == 1 and self.selected_character_id:
            return self.sync_character_form() is not None
        if current_tab == 2 and self.selected_map_id:
            return self.sync_map_form() is not None
        return True

    def save_as(self):
        path = filedialog.askdirectory(title="另存到知识库文件夹")
        if not path:
            return
        if not self.sync_current_form():
            return
        if not self.validate_before_save():
            return
        base_path = Path(path)
        old_data_path = self.data_path
        old_rules_path = self.rules_path
        try:
            self.data_path = base_path
            self.rules_path = self.rules_path_for_data_path(base_path)
            saved_files = self.save_workspace(self.data_path, self.rules_path, only_changed=False)
        except Exception as exc:
            self.data_path = old_data_path
            self.rules_path = old_rules_path
            messagebox.showerror("另存失败", str(exc))
            return
        self.clear_history()
        self.refresh_all()
        self.show_save_all_success(saved_files)

    def validate_before_save(self):
        result = validate_workspace_for_save(self.data, self.rules_data)
        if not result.problems:
            return True
        title, message = build_save_validation_report(result)
        messagebox.showwarning(title, message)
        self.status_var.set(f"保存前校验失败：{len(result.problems)} 个引用问题")
        return False

    def validate_refs(self):
        if not self.sync_current_form():
            return
        result = validate_workspace(self.data, self.parse_int, self.rules_data)
        saved_files = self.save_data(only_changed=True)
        self.refresh_all()
        title, message = build_validation_report(result, saved_files)
        if result.problems or result.warnings:
            messagebox.showwarning(title, message)
        else:
            messagebox.showinfo(title, message)
