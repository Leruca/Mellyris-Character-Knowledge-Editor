from tkinter import messagebox


class CoreModelMixin:
    def rows_for_kind(self, kind):
        if kind == "entry":
            return self.data["entries"]
        if kind == "map":
            return self.data["maps"]
        return self.data["characters"]

    def refresh_for_kind(self, kind):
        if kind == "entry":
            self.refresh_entries()
        elif kind == "map":
            self.refresh_maps()
        else:
            self.refresh_characters()
            self.refresh_output_combo()

    def all_categories(self):
        categories = set()
        for row in self.data.get("entries", []) + self.data.get("characters", []):
            category = row.get("category", "")
            if not category:
                continue
            parts = [p for p in category.split("/") if p]
            for i in range(1, len(parts) + 1):
                categories.add("/".join(parts[:i]))
        return sorted(categories)

    def all_ids(self):
        return [x["id"] for x in self.data.get("entries", [])] + [
            x["id"] for x in self.data.get("characters", [])
        ] + [x["id"] for x in self.data.get("maps", [])] + [x["id"] for x in self.rules_data.get("rules", [])]

    def get_entry(self, entry_id):
        return next((x for x in self.data.get("entries", []) if x["id"] == entry_id), None)

    def get_character(self, character_id):
        return next((x for x in self.data.get("characters", []) if x["id"] == character_id), None)

    def get_map(self, map_id):
        return next((x for x in self.data.get("maps", []) if x["id"] == map_id), None)

    def sync_character_location_link(self, character_id, old_location, new_location):
        if old_location and old_location != new_location:
            old_map = self.get_map(old_location)
            if old_map:
                old_map["relatedCharacters"] = [
                    x for x in old_map.get("relatedCharacters", []) if x != character_id
                ]
        if new_location:
            new_map = self.get_map(new_location)
            if new_map:
                related = new_map.setdefault("relatedCharacters", [])
                if character_id not in related:
                    related.append(character_id)

    def sync_map_location_links(self, map_id, related_character_ids):
        related_set = set(related_character_ids)
        current_map = self.get_map(map_id)
        if current_map is not None:
            related = current_map.setdefault("relatedCharacters", [])
            for character_id in related_character_ids:
                if character_id not in related:
                    related.append(character_id)
        for character in self.data.get("characters", []):
            character_id = character.get("id")
            if character_id in related_set:
                old_location = character.get("location", "")
                if old_location and old_location != map_id:
                    old_map = self.get_map(old_location)
                    if old_map:
                        old_map["relatedCharacters"] = [
                            x for x in old_map.get("relatedCharacters", []) if x != character_id
                        ]
                character["location"] = map_id
            elif character.get("location") == map_id:
                character["location"] = ""

    def level_from_parent(self, parent_id, fallback="1"):
        if parent_id:
            parent = self.lookup_id(parent_id)
            if parent:
                return self.effective_level(parent) + 1
        try:
            return int(fallback or "1")
        except ValueError:
            messagebox.showerror("错误", "层级必须是数字，或填写有效父条目 ID 自动推导")
            raise

    def map_level_from_parent(self, parent_id, fallback="1"):
        if parent_id:
            parent = self.get_map(parent_id)
            if parent:
                return self.effective_level(parent) + 1
            messagebox.showerror("错误", "父地图 ID 必须为空或填写有效地图 ID")
            raise ValueError
        try:
            return int(fallback or "1")
        except ValueError:
            messagebox.showerror("错误", "层级必须是数字，或填写有效父地图 ID 自动推导")
            raise
