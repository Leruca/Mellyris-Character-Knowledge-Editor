import json
import re

from app.constants import (
    CHARACTER_DIR_NAME,
    CATEGORY_ORDER_FILE,
    DATA_DIR,
    ENTRY_DIR_NAME,
    LEGACY_DATA_FILE,
    MAP_DIR_NAME,
    RULE_TYPES,
)
from app.defaults import default_data, default_rules


class StorageMixin:
    def load_data(self, path):
        if path.exists() and path.is_dir():
            return self.load_data_dir(path)
        if path.exists() and path.is_file():
            return self.load_json_file(path)
        if DATA_DIR.exists():
            self.data_path = DATA_DIR
            return self.load_data_dir(DATA_DIR)
        if LEGACY_DATA_FILE.exists():
            data = self.load_json_file(LEGACY_DATA_FILE)
            self.data_path = DATA_DIR
            self.save_data(DATA_DIR, data)
            return data
        data = default_data()
        self.save_data(DATA_DIR, data)
        return data

    def load_data_dir(self, path):
        data = {"schema": 1, "entries": [], "characters": [], "maps": []}
        for item_path in sorted((path / ENTRY_DIR_NAME).glob("*.json")):
            data["entries"].append(self.load_json_file(item_path))
        for item_path in sorted((path / CHARACTER_DIR_NAME).glob("*.json")):
            data["characters"].append(self.load_json_file(item_path))
        for item_path in sorted((path / MAP_DIR_NAME).glob("*.json")):
            data["maps"].append(self.load_json_file(item_path))
        if not data["entries"] and not data["characters"] and not data["maps"]:
            data = default_data()
            self.save_data(path, data)
        return data

    def load_category_order(self, data_path=None, rules_path=None):
        order = {}
        for scope, base_path in [("data", data_path or self.data_path), ("rules", rules_path or self.rules_path)]:
            path = base_path / CATEGORY_ORDER_FILE
            if path.exists():
                loaded = self.load_json_file(path)
                if isinstance(loaded, dict):
                    order.update(loaded)
        return order

    def save_category_order(self):
        if not hasattr(self, "category_order"):
            return []
        saved = []
        for scope, base_path in [("data", self.data_path), ("rules", self.rules_path)]:
            scoped = {k: v for k, v in self.category_order.items() if k.startswith(scope + ":")}
            if not scoped:
                continue
            path = base_path / CATEGORY_ORDER_FILE
            text = json.dumps(scoped, ensure_ascii=False, indent=2)
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists() and path.read_text(encoding="utf-8-sig") == text:
                continue
            path.write_text(text, encoding="utf-8")
            saved.append(path)
        return saved

    def load_json_file(self, path):
        try:
            with path.open("r", encoding="utf-8-sig") as f:
                return json.load(f)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"JSON 格式错误：\n{path}\n第 {exc.lineno} 行，第 {exc.colno} 列：{exc.msg}"
            ) from exc
        except UnicodeDecodeError as exc:
            raise ValueError(f"文件编码不是 UTF-8：\n{path}\n{exc}") from exc
        except OSError as exc:
            raise ValueError(f"无法读取文件：\n{path}\n{exc}") from exc

    def load_rules(self, path):
        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ValueError(f"无法创建或访问规则目录：\n{path}\n{exc}") from exc
        rules = []
        for folder in RULE_TYPES:
            for item_path in sorted((path / folder).glob("*.json")):
                rules.append(self.load_json_file(item_path))
        if not rules:
            data = default_rules()
            self.save_rules(path, data)
            return data
        return {"schema": 1, "rules": rules}

    def save_rules(self, path=None, data=None, only_changed=False):
        path = path or self.rules_path
        data = data or self.rules_data
        saved = []
        for folder in RULE_TYPES:
            folder_path = path / folder
            folder_path.mkdir(parents=True, exist_ok=True)
            items = [x for x in data.get("rules", []) if x.get("type") == folder]
            saved.extend(self.save_items(folder_path, items, only_changed=only_changed))
        return saved

    def save_data(self, path=None, data=None, only_changed=False):
        path = path or self.data_path
        data = data or self.data
        if path.suffix.lower() == ".json":
            text = json.dumps(data, ensure_ascii=False, indent=2)
            try:
                if only_changed and path.exists() and path.read_text(encoding="utf-8-sig") == text:
                    return []
                with path.open("w", encoding="utf-8") as f:
                    f.write(text)
            except OSError as exc:
                raise ValueError(f"无法保存文件：\n{path}\n{exc}") from exc
            return [path]
        return self.save_data_dir(path, data, only_changed=only_changed)

    def save_data_dir(self, path, data, only_changed=False):
        entries_dir = path / ENTRY_DIR_NAME
        characters_dir = path / CHARACTER_DIR_NAME
        maps_dir = path / MAP_DIR_NAME
        try:
            entries_dir.mkdir(parents=True, exist_ok=True)
            characters_dir.mkdir(parents=True, exist_ok=True)
            maps_dir.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ValueError(f"无法创建知识库目录：\n{path}\n{exc}") from exc
        saved = []
        saved.extend(self.save_items(entries_dir, data.get("entries", []), only_changed=only_changed))
        saved.extend(self.save_items(characters_dir, data.get("characters", []), only_changed=only_changed))
        saved.extend(self.save_items(maps_dir, data.get("maps", []), only_changed=only_changed))
        return saved

    def save_workspace(self, data_path=None, rules_path=None, only_changed=False):
        saved = []
        saved.extend(self.save_data(data_path or self.data_path, self.data, only_changed=only_changed))
        saved.extend(self.save_rules(rules_path or self.rules_path, self.rules_data, only_changed=only_changed))
        saved.extend(self.save_category_order())
        return saved

    def save_items(self, folder, items, only_changed=False):
        expected = set()
        saved = []
        for item in items:
            file_path = folder / f"{self.safe_filename(item['id'])}.json"
            expected.add(file_path.name)
            if folder.name == MAP_DIR_NAME:
                item.pop("category", None)
            text = json.dumps(item, ensure_ascii=False, indent=2)
            try:
                if only_changed and file_path.exists() and file_path.read_text(encoding="utf-8-sig") == text:
                    continue
                with file_path.open("w", encoding="utf-8") as f:
                    f.write(text)
            except OSError as exc:
                raise ValueError(f"无法保存文件：\n{file_path}\n{exc}") from exc
            saved.append(file_path)
        for old_file in folder.glob("*.json"):
            if old_file.name not in expected:
                try:
                    old_file.unlink()
                except OSError as exc:
                    raise ValueError(f"无法删除旧文件：\n{old_file}\n{exc}") from exc
        return saved

    def safe_filename(self, item_id):
        return re.sub(r'[<>:"/\\|?*]+', "_", item_id)
