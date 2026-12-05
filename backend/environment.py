import numpy as np
from backend.config import CONFIG


def get_crop_locations():
    # ---------- Generate crop locations ----------
    field_width = CONFIG["field_width"]; field_height = CONFIG["field_height"]

    crop_x = np.linspace(1, field_width - 1, CONFIG["crop_columns"])
    crop_y = np.linspace(1, field_height - 1, CONFIG["crop_rows"])
    xx, yy = np.meshgrid(crop_x, crop_y)

    return xx, yy


def apply_periodic_boundaries(x, y):
    # ---------- Periodic field boundaries ----------
    # Agents leaving one side enter from the opposite side.
    field_width = CONFIG["field_width"]; field_height = CONFIG["field_height"]

    x = x % field_width
    y = y % field_height

    return x, y
