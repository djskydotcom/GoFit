import copy
import io
import os
import sys
import tempfile
import tkinter as tk
import unittest
from types import SimpleNamespace

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import GoFit


class Value:
    def __init__(self, value):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class GoFitTests(unittest.TestCase):
    def make_app(self):
        app = GoFit.__new__(GoFit)
        app.glyph = "O"
        app.font_path = None
        app.bg = "#20242b"
        app.bg2 = "#ff9b8f"
        app.border_color = "#ff9b8f"
        app.source_path = r"C:\images\source.png"
        app.background_image_path = None
        app.ai_subject_mask = None
        app.mask_layers = [{"name": "Mask 01", "glyph": "O", "enabled": True, "combine": "Add"}]
        app.active_layer = 0

        for name in (
            "ratio", "size", "xpos", "ypos", "rotation", "xstretch", "ystretch",
            "glyph_visibility", "glyph_reveal", "reveal_direction", "invert",
            "show_outline", "show_mask", "bg_mode", "blur_radius", "bg_darkness",
            "bg_zoom", "glyph_enabled", "gradient_direction", "border_width",
            "border_style", "border_placement", "decoration_glyph", "repeat_size",
            "repeat_spacing", "foreground_mode", "copy_layout", "copy_count",
            "copy_columns", "copy_x_spacing", "copy_y_spacing", "copy_scale_step",
            "copy_rotation_step", "image_zoom", "image_x", "image_y", "image_rotation",
            "image_skew_x", "image_skew_y", "image_turn_x", "image_turn_y",
            "show_image_bounds", "show_grid", "snap_grid", "grid_thirds",
            "grid_divisions", "grid_opacity",
        ):
            setattr(app, name, Value({
                "ratio": "16:9",
                "bg_mode": "Transparent",
                "copy_layout": "Grid",
                "copy_count": 4,
                "copy_columns": 2,
                "copy_x_spacing": 10,
                "copy_y_spacing": 20,
                "copy_scale_step": 5,
                "copy_rotation_step": 15,
            }.get(name, 0)))
        app.ratio.set("16:9")
        app.bg_mode.set("Transparent")
        app.copy_layout.set("Grid")
        app.copy_count.set(4)
        app.copy_columns.set(2)
        app.copy_x_spacing.set(10)
        app.copy_y_spacing.set(20)
        app.copy_scale_step.set(5)
        app.copy_rotation_step.set(15)
        return app

    def test_copy_transforms_grid_layout(self):
        app = self.make_app()
        transforms = app.copy_transforms()
        self.assertEqual(
            transforms,
            [(0, 0, 0, 0), (10, 0, 5, 15), (0, 20, 10, 30), (10, 20, 15, 45)],
        )

    def test_perspective_solver_reconstructs_linear_system(self):
        app = self.make_app()
        result = app._solve_linear(
            [[3, 1], [1, 2]],
            [9, 8],
        )
        self.assertEqual(result, [2.0, 3.0])

    def test_transparent_background_has_alpha_zero(self):
        app = self.make_app()
        app.bg_mode.set("Transparent")
        image = app.build_background((32, 20))
        self.assertEqual(image.mode, "RGBA")
        self.assertEqual(image.size, (32, 20))
        self.assertEqual(image.getpixel((10, 10)), (0, 0, 0, 0))

    def test_project_document_is_json_safe_and_round_trips_mask(self):
        app = self.make_app()
        app.ai_subject_mask = Image.new("L", (8, 8), 127)
        document = app._project_document()

        import json
        encoded = json.dumps(document)
        decoded = json.loads(encoded)

        self.assertEqual(decoded["format"], "gofit-project")
        self.assertEqual(decoded["version"], 1)
        self.assertEqual(decoded["settings"]["ratio"], "16:9")
        self.assertEqual(decoded["settings"]["copy_layout"], "Grid")
        self.assertEqual(decoded["mask_layers"], app.mask_layers)
        self.assertTrue(decoded["ai_subject_mask_png"])

    def test_project_document_copies_mask_layer_data(self):
        app = self.make_app()
        app.mask_layers[0]["name"] = "Original"
        document = app._project_document()
        document["mask_layers"][0]["name"] = "Changed copy"
        self.assertEqual(app.mask_layers[0]["name"], "Original")

    def test_shortcut_rows_can_be_activated(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        root.withdraw()
        try:
            menu = tk.Menu(root, tearoff=False)
            GoFit.refresh_shortcut_menu(
                SimpleNamespace(shortcut_menu=menu, open_help_center=lambda: None)
            )
            headings = {"CANVAS", "PROJECT + HISTORY", "MASK REPAIR"}
            for index in range(menu.index("end") + 1):
                if menu.type(index) != "command":
                    continue
                label = menu.entrycget(index, "label")
                if label in headings:
                    self.assertEqual(str(menu.entrycget(index, "state")), "disabled")
                else:
                    menu.activate(index)
                    self.assertEqual(menu.index("active"), index, label)
        finally:
            root.destroy()


if __name__ == "__main__":
    unittest.main()
