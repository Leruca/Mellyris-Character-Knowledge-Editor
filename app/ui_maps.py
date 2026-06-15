import tkinter as tk
from tkinter import messagebox, ttk

from app.grid_map import TERRAIN_TYPES, cell_key, default_grid_data, fill_terrain, normalize_grid_data, resize_grid_data, set_terrain_brush
from app.map_generator import GENERATOR_TYPES, generate_grid_map


class MapUIMixin:
    def create_map_tab(self):
        tab = ttk.Frame(self.tabs, padding=8)
        self.tabs.add(tab, text="地图")
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(1, weight=1)

        search_frame = ttk.Frame(tab)
        search_frame.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 6))
        search_frame.columnconfigure(1, weight=1)
        ttk.Label(search_frame, text="搜索").grid(row=0, column=0, padx=(0, 6))
        self.map_search_var = tk.StringVar()
        self.map_search_var.trace_add("write", lambda *_: self.refresh_maps())
        ttk.Entry(search_frame, textvariable=self.map_search_var).grid(row=0, column=1, sticky="ew")

        left = ttk.Frame(tab)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(0, weight=1)
        left.columnconfigure(0, weight=1)
        self.map_tree = ttk.Treeview(left, show="tree")
        self.map_tree.grid(row=0, column=0, sticky="nsew")
        self.configure_tree_tags(self.map_tree)
        self.map_tree.bind("<<TreeviewSelect>>", self.on_map_select)
        self.bind_tree_tools(self.map_tree, "map")
        map_scroll = ttk.Scrollbar(left, orient="vertical", command=self.map_tree.yview)
        map_scroll.grid(row=0, column=1, sticky="ns")
        self.map_tree.configure(yscrollcommand=map_scroll.set)

        buttons = ttk.Frame(left)
        buttons.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        ttk.Button(buttons, text="新增地图", command=self.new_map).pack(side="left", padx=2)
        ttk.Button(buttons, text="删除地图", command=self.delete_map).pack(side="left", padx=2)

        form = ttk.Frame(tab)
        form.grid(row=1, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)
        form.rowconfigure(4, weight=1)
        form.rowconfigure(7, weight=2)
        self.map_vars = {
            "id": tk.StringVar(),
            "name": tk.StringVar(),
            "parent": tk.StringVar(),
            "level": tk.StringVar(value="1"),
            "relatedCharacters": tk.StringVar(),
        }
        labels = [
            ("ID", "id"),
            ("名字", "name"),
            ("父地图 ID", "parent"),
            ("层级", "level"),
        ]
        self.map_widgets = {}
        for row, (label, key) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", pady=2)
            widget = ttk.Entry(form, textvariable=self.map_vars[key])
            widget.grid(row=row, column=1, sticky="ew", pady=2)
            self.map_widgets[key] = widget
        self.bind_reference_entry(self.map_widgets["parent"], lambda: [x["id"] for x in self.data.get("maps", [])])
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择父地图",
                self.map_vars["parent"],
                kinds={"maps"},
                multi=False,
            ),
        ).grid(row=2, column=2, sticky="w", padx=(4, 0), pady=2)

        ttk.Label(form, text="描述").grid(row=4, column=0, sticky="nw", pady=2)
        self.map_description = tk.Text(form, wrap="word", height=12)
        self.map_description.grid(row=4, column=1, sticky="nsew", pady=2)
        ttk.Label(form, text="关联角色 ID，逗号分隔").grid(row=5, column=0, sticky="w", pady=2)
        related_entry = ttk.Entry(form, textvariable=self.map_vars["relatedCharacters"])
        related_entry.grid(row=5, column=1, sticky="ew", pady=2)
        self.bind_reference_entry(related_entry)
        ttk.Button(
            form,
            text="选择",
            command=lambda: self.select_entry_references(
                "选择关联角色",
                self.map_vars["relatedCharacters"],
                kinds={"characters"},
            ),
        ).grid(row=5, column=2, sticky="w", padx=(4, 0), pady=2)
        self.create_grid_map_editor(form, row=6)
        ttk.Button(form, text="保存地图", command=self.save_map_form).grid(row=8, column=1, sticky="e", pady=(8, 0))

    def create_grid_map_editor(self, parent, row):
        frame = ttk.LabelFrame(parent, text="格子地图")
        frame.grid(row=row, column=0, columnspan=3, sticky="nsew", pady=(8, 0))
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(1, weight=1)
        self.current_map_grid = default_grid_data()
        self.grid_zoom = 1.0
        self.grid_tool_mode = tk.StringVar(value="paint")
        self.grid_brush_size_var = tk.StringVar(value="1")
        self.grid_preview_id = None
        controls = ttk.Frame(frame)
        controls.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        self.map_grid_enabled_var = tk.BooleanVar(value=False)
        self.map_grid_width_var = tk.StringVar(value=str(self.current_map_grid["width"]))
        self.map_grid_height_var = tk.StringVar(value=str(self.current_map_grid["height"]))
        self.map_grid_terrain_var = tk.StringVar(value="plain")
        ttk.Checkbutton(controls, text="启用格子地图", variable=self.map_grid_enabled_var, command=self.toggle_grid_map_enabled).pack(side="left", padx=(0, 10))
        ttk.Label(controls, text="宽").pack(side="left")
        ttk.Entry(controls, textvariable=self.map_grid_width_var, width=5).pack(side="left", padx=(2, 8))
        ttk.Label(controls, text="高").pack(side="left")
        ttk.Entry(controls, textvariable=self.map_grid_height_var, width=5).pack(side="left", padx=(2, 8))
        ttk.Button(controls, text="应用尺寸", command=self.apply_map_grid_size).pack(side="left", padx=2)
        ttk.Button(controls, text="自动生成", command=self.open_map_generator_dialog).pack(side="left", padx=(12, 2))
        ttk.Button(controls, text="缩小", command=lambda: self.zoom_grid_map(0.8)).pack(side="left", padx=(12, 2))
        ttk.Button(controls, text="放大", command=lambda: self.zoom_grid_map(1.25)).pack(side="left", padx=2)
        ttk.Button(controls, text="重置缩放", command=self.reset_grid_zoom).pack(side="left", padx=2)

        self.grid_tool_frame = ttk.Frame(frame)
        self.grid_tool_frame.grid(row=1, column=0, sticky="nsw", padx=(0, 8))
        ttk.Label(self.grid_tool_frame, text="工具").pack(anchor="w")
        ttk.Radiobutton(self.grid_tool_frame, text="拖动", variable=self.grid_tool_mode, value="pan").pack(anchor="w", pady=(4, 0))
        ttk.Radiobutton(self.grid_tool_frame, text="地形", variable=self.grid_tool_mode, value="paint").pack(anchor="w")
        ttk.Radiobutton(self.grid_tool_frame, text="油漆桶", variable=self.grid_tool_mode, value="fill").pack(anchor="w")
        ttk.Separator(self.grid_tool_frame, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(self.grid_tool_frame, text="画笔大小").pack(anchor="w")
        ttk.Spinbox(self.grid_tool_frame, from_=1, to=25, textvariable=self.grid_brush_size_var, width=6, command=self.draw_grid_map).pack(anchor="w")
        ttk.Scale(self.grid_tool_frame, from_=1, to=25, orient="horizontal", command=self.on_grid_brush_scale).pack(fill="x", pady=(2, 6))
        ttk.Separator(self.grid_tool_frame, orient="horizontal").pack(fill="x", pady=6)
        ttk.Label(self.grid_tool_frame, text="地形").pack(anchor="w")
        self.map_grid_terrain_labels = {spec["label"]: key for key, spec in TERRAIN_TYPES.items()}
        self.map_grid_terrain_display_var = tk.StringVar(value=TERRAIN_TYPES["plain"]["label"])
        terrain_box = ttk.Combobox(
            self.grid_tool_frame,
            textvariable=self.map_grid_terrain_display_var,
            values=list(self.map_grid_terrain_labels),
            width=10,
            state="readonly",
        )
        terrain_box.pack(anchor="w", fill="x")
        terrain_box.bind("<<ComboboxSelected>>", self.on_grid_terrain_selected)

        self.grid_canvas = tk.Canvas(frame, height=260, background="#FFFFFF", highlightthickness=1, highlightbackground="#A0A0A0")
        self.grid_canvas.grid(row=1, column=1, sticky="nsew")
        self.grid_canvas.bind("<Button-1>", self.on_grid_button_press)
        self.grid_canvas.bind("<B1-Motion>", self.on_grid_drag)
        self.grid_canvas.bind("<Motion>", self.update_grid_brush_preview)
        self.grid_canvas.bind("<Leave>", self.clear_grid_brush_preview)
        self.grid_canvas.bind("<MouseWheel>", self.on_grid_mousewheel)
        self.update_grid_map_visibility()

    def refresh_maps(self):
        self.refresh_tree(self.map_tree, self.data.get("maps", []), self.map_search_var.get(), use_categories=False)

    def on_map_select(self, _event=None):
        selected = self.map_tree.selection()
        if not selected:
            return
        item = self.get_map(selected[0])
        if item:
            if not self.ensure_map_selection_can_change(item["id"]):
                return
            self.selected_map_id = item["id"]
            self.load_map_form(item)

    def load_map_form(self, item):
        self.map_vars["id"].set(item.get("id", ""))
        self.map_vars["name"].set(item.get("name", ""))
        self.map_vars["parent"].set(item.get("parent", ""))
        self.map_vars["level"].set(str(item.get("level", 1)))
        self.map_vars["relatedCharacters"].set(", ".join(item.get("relatedCharacters", [])))
        self.map_description.delete("1.0", "end")
        self.map_description.insert("1.0", item.get("description", ""))
        self.current_map_grid = normalize_grid_data(item.get("grid", {}))
        self.map_grid_enabled_var.set(bool(self.current_map_grid.get("enabled")))
        self.map_grid_width_var.set(str(self.current_map_grid["width"]))
        self.map_grid_height_var.set(str(self.current_map_grid["height"]))
        self.update_grid_map_visibility()
        self.draw_grid_map()

    def create_map(self, parent="", name="新地图"):
        base = "map.new_map"
        map_id = base
        i = 1
        while self.get_map(map_id):
            i += 1
            map_id = f"{base}_{i}"
        item = {
            "id": map_id,
            "name": name,
            "category": "",
            "parent": parent,
            "level": self.map_level_from_parent(parent, fallback="1") if parent else 1,
            "description": "",
            "relatedCharacters": [],
            "grid": default_grid_data(),
        }
        self.data.setdefault("maps", []).append(item)
        self.selected_map_id = map_id
        self.refresh_maps()
        self.map_tree.selection_set(map_id)
        self.load_map_form(item)
        self.save_data()

    def new_map(self):
        self.create_map()

    def sync_map_form(self, show_errors=True):
        map_id = self.map_vars["id"].get().strip()
        if not map_id:
            if show_errors:
                messagebox.showerror("错误", "ID 不能为空")
            return None
        existing = self.get_map(map_id)
        if existing is None and self.selected_map_id and self.selected_map_id != map_id:
            existing = self.get_map(self.selected_map_id)
        if existing is None:
            existing = {}
            self.data.setdefault("maps", []).append(existing)
        parent_id = self.map_vars["parent"].get().strip()
        try:
            level = self.map_level_from_parent(parent_id, fallback=self.map_vars["level"].get().strip() or "1")
        except ValueError:
            return None
        existing.update(
            {
                "id": map_id,
                "name": self.map_vars["name"].get().strip() or map_id,
                "category": "",
                "parent": parent_id,
                "level": level,
                "description": self.map_description.get("1.0", "end").strip(),
                "relatedCharacters": self.split_list(self.map_vars["relatedCharacters"].get()),
                "grid": self.read_map_grid(),
            }
        )
        self.sync_map_location_links(map_id, existing.get("relatedCharacters", []))
        self.selected_map_id = map_id
        return map_id

    def read_map_grid(self):
        grid = normalize_grid_data(getattr(self, "current_map_grid", {}))
        grid["enabled"] = bool(self.map_grid_enabled_var.get())
        return grid

    def save_map_form(self):
        map_id = self.sync_map_form()
        if not map_id:
            return
        if not self.validate_before_save():
            return
        self.save_data()
        self.refresh_maps()
        self.show_save_success(map_id)

    def apply_map_grid_size(self):
        grid = normalize_grid_data(getattr(self, "current_map_grid", {}))
        grid = resize_grid_data(grid, self.map_grid_width_var.get(), self.map_grid_height_var.get())
        grid["enabled"] = bool(self.map_grid_enabled_var.get())
        self.current_map_grid = grid
        self.map_grid_width_var.set(str(grid["width"]))
        self.map_grid_height_var.set(str(grid["height"]))
        self.draw_grid_map()

    def toggle_grid_map_enabled(self):
        grid = normalize_grid_data(getattr(self, "current_map_grid", {}))
        grid["enabled"] = bool(self.map_grid_enabled_var.get())
        self.current_map_grid = grid
        self.update_grid_map_visibility()
        self.draw_grid_map()

    def update_grid_map_visibility(self):
        if not hasattr(self, "grid_canvas"):
            return
        if self.map_grid_enabled_var.get():
            self.grid_tool_frame.grid()
            self.grid_canvas.grid()
        else:
            self.grid_tool_frame.grid_remove()
            self.grid_canvas.grid_remove()

    def zoom_grid_map(self, factor):
        self.grid_zoom = max(0.4, min(3.0, getattr(self, "grid_zoom", 1.0) * factor))
        self.draw_grid_map()

    def reset_grid_zoom(self):
        self.grid_zoom = 1.0
        self.draw_grid_map()

    def on_grid_mousewheel(self, event):
        self.zoom_grid_map(1.1 if event.delta > 0 else 0.9)
        return "break"

    def on_grid_button_press(self, event):
        if self.grid_tool_mode.get() == "pan":
            self.grid_canvas.scan_mark(event.x, event.y)
            return
        self.paint_grid_terrain(event)

    def on_grid_drag(self, event):
        if self.grid_tool_mode.get() == "pan":
            self.grid_canvas.scan_dragto(event.x, event.y, gain=1)
            return
        if self.grid_tool_mode.get() == "fill":
            return
        self.paint_grid_terrain(event)

    def paint_grid_terrain(self, event):
        if not getattr(self, "selected_map_id", None):
            return
        if not self.map_grid_enabled_var.get():
            return
        grid = normalize_grid_data(getattr(self, "current_map_grid", {}))
        size = max(4, int(grid["cellSize"] * getattr(self, "grid_zoom", 1.0)))
        x = int(self.grid_canvas.canvasx(event.x) // size) - 1
        y = int(self.grid_canvas.canvasy(event.y) // size) - 1
        terrain = self.map_grid_terrain_var.get()
        if self.grid_tool_mode.get() == "fill":
            self.current_map_grid = fill_terrain(grid, x, y, terrain)
        else:
            self.current_map_grid = set_terrain_brush(grid, x, y, terrain, self.grid_brush_size())
        self.draw_grid_map()

    def on_grid_terrain_selected(self, _event=None):
        self.map_grid_terrain_var.set(self.map_grid_terrain_labels.get(self.map_grid_terrain_display_var.get(), "plain"))

    def on_grid_brush_scale(self, value):
        self.grid_brush_size_var.set(str(max(1, min(25, int(float(value))))))

    def grid_brush_size(self):
        try:
            return max(1, min(25, int(float(self.grid_brush_size_var.get()))))
        except (TypeError, ValueError):
            return 1

    def update_grid_brush_preview(self, event):
        if not self.map_grid_enabled_var.get() or self.grid_tool_mode.get() == "pan":
            self.clear_grid_brush_preview()
            return
        grid = normalize_grid_data(getattr(self, "current_map_grid", {}))
        size = max(4, int(grid["cellSize"] * getattr(self, "grid_zoom", 1.0)))
        x = int(self.grid_canvas.canvasx(event.x) // size) - 1
        y = int(self.grid_canvas.canvasy(event.y) // size) - 1
        if x < 0 or y < 0 or x >= grid["width"] or y >= grid["height"]:
            self.clear_grid_brush_preview()
            return
        brush_size = 1 if self.grid_tool_mode.get() == "fill" else self.grid_brush_size()
        before = (brush_size - 1) // 2
        after = brush_size // 2
        left = (x - before + 1) * size
        top = (y - before + 1) * size
        right = (x + after + 2) * size
        bottom = (y + after + 2) * size
        if self.grid_preview_id:
            self.grid_canvas.coords(self.grid_preview_id, left, top, right, bottom)
        else:
            self.grid_preview_id = self.grid_canvas.create_rectangle(
                left,
                top,
                right,
                bottom,
                outline="#111827",
                width=2,
                dash=(4, 2),
            )

    def clear_grid_brush_preview(self, _event=None):
        if self.grid_preview_id and hasattr(self, "grid_canvas"):
            self.grid_canvas.delete(self.grid_preview_id)
        self.grid_preview_id = None

    def draw_grid_map(self):
        if not hasattr(self, "grid_canvas"):
            return
        grid = normalize_grid_data(getattr(self, "current_map_grid", {}))
        size = max(4, int(grid["cellSize"] * getattr(self, "grid_zoom", 1.0)))
        width_px = (grid["width"] + 2) * size
        height_px = (grid["height"] + 2) * size
        self.grid_canvas.delete("all")
        self.grid_preview_id = None
        self.grid_canvas.configure(scrollregion=(0, 0, width_px, height_px))
        for y in range(grid["height"]):
            x = 0
            while x < grid["width"]:
                terrain = grid["terrain"].get(cell_key(x, y), "plain")
                end_x = x + 1
                while end_x < grid["width"] and grid["terrain"].get(cell_key(end_x, y), "plain") == terrain:
                    end_x += 1
                spec = TERRAIN_TYPES.get(terrain, TERRAIN_TYPES["plain"])
                left = (x + 1) * size
                top = (y + 1) * size
                self.grid_canvas.create_rectangle(
                    left,
                    top,
                    (end_x + 1) * size,
                    top + size,
                    fill=spec["color"],
                    outline="#D0D0D0",
                )
                x = end_x

    def open_map_generator_dialog(self):
        if not getattr(self, "selected_map_id", None):
            messagebox.showwarning("无法生成", "请先选择一个地图。")
            return
        dialog = tk.Toplevel(self)
        dialog.title("自动生成格子地图")
        dialog.transient(self)
        dialog.grab_set()
        dialog.columnconfigure(1, weight=1)
        dialog.rowconfigure(6, weight=1)

        kind_labels = {label: key for key, label in GENERATOR_TYPES.items()}
        density_labels = {"稀疏": "sparse", "普通": "normal", "密集": "dense"}
        preview_grid = {"value": None}
        kind_var = tk.StringVar(value=GENERATOR_TYPES["wilderness_road"])
        width_var = tk.StringVar(value=self.map_grid_width_var.get() or "30")
        height_var = tk.StringVar(value=self.map_grid_height_var.get() or "20")
        density_var = tk.StringVar(value="普通")
        seed_var = tk.StringVar()

        fields = [
            ("类型", kind_var, list(kind_labels)),
            ("宽", width_var, None),
            ("高", height_var, None),
            ("密度", density_var, list(density_labels)),
            ("种子", seed_var, None),
        ]
        for row, (label, var, values) in enumerate(fields):
            ttk.Label(dialog, text=label).grid(row=row, column=0, sticky="w", padx=8, pady=4)
            if values:
                ttk.Combobox(dialog, textvariable=var, values=values, state="readonly").grid(row=row, column=1, sticky="ew", padx=8, pady=4)
            else:
                ttk.Entry(dialog, textvariable=var).grid(row=row, column=1, sticky="ew", padx=8, pady=4)

        preview = tk.Canvas(dialog, width=520, height=340, background="#FFFFFF", highlightthickness=1, highlightbackground="#A0A0A0")
        preview.grid(row=6, column=0, columnspan=2, sticky="nsew", padx=8, pady=8)

        buttons = ttk.Frame(dialog)
        buttons.grid(row=7, column=0, columnspan=2, sticky="e", padx=8, pady=(0, 8))

        def generate_preview():
            grid = generate_grid_map(
                kind=kind_labels.get(kind_var.get(), "wilderness_road"),
                width=width_var.get(),
                height=height_var.get(),
                seed=seed_var.get(),
                density=density_labels.get(density_var.get(), "normal"),
            )
            preview_grid["value"] = grid
            draw_grid_preview(preview, grid)

        def apply_preview():
            grid = preview_grid["value"]
            if not grid:
                generate_preview()
                grid = preview_grid["value"]
            if not grid:
                return
            if not messagebox.askyesno("确认覆盖", "这会覆盖当前格子地图，是否继续？", parent=dialog):
                return
            self.current_map_grid = normalize_grid_data(grid)
            self.map_grid_enabled_var.set(True)
            self.map_grid_width_var.set(str(self.current_map_grid["width"]))
            self.map_grid_height_var.set(str(self.current_map_grid["height"]))
            self.update_grid_map_visibility()
            self.draw_grid_map()
            dialog.destroy()

        ttk.Button(buttons, text="生成预览", command=generate_preview).pack(side="left", padx=2)
        ttk.Button(buttons, text="应用到当前地图", command=apply_preview).pack(side="left", padx=2)
        ttk.Button(buttons, text="关闭", command=dialog.destroy).pack(side="left", padx=2)
        generate_preview()


    def delete_map(self):
        if not self.selected_map_id:
            return
        if not messagebox.askyesno("确认删除", f"删除地图 {self.selected_map_id}？"):
            return
        self.push_undo_state()
        self.data["maps"] = [x for x in self.data.get("maps", []) if x["id"] != self.selected_map_id]
        for row in self.data.get("maps", []):
            if row.get("parent") == self.selected_map_id:
                row["parent"] = ""
        self.selected_map_id = None
        self.save_data()
        self.refresh_maps()


def draw_grid_preview(canvas, grid):
    grid = normalize_grid_data(grid)
    canvas.delete("all")
    width = max(1, grid["width"])
    height = max(1, grid["height"])
    canvas_width = max(1, int(canvas["width"]))
    canvas_height = max(1, int(canvas["height"]))
    size = max(2, min(canvas_width // width, canvas_height // height))
    offset_x = (canvas_width - width * size) // 2
    offset_y = (canvas_height - height * size) // 2
    for y in range(height):
        x = 0
        while x < width:
            terrain = grid["terrain"].get(cell_key(x, y), "plain")
            end_x = x + 1
            while end_x < width and grid["terrain"].get(cell_key(end_x, y), "plain") == terrain:
                end_x += 1
            spec = TERRAIN_TYPES.get(terrain, TERRAIN_TYPES["plain"])
            left = offset_x + x * size
            top = offset_y + y * size
            canvas.create_rectangle(left, top, offset_x + end_x * size, top + size, fill=spec["color"], outline="")
            x = end_x
