import numpy as np
from backend.config import CONFIG


def get_crop_locations():
    # ---------- Generate crop locations ----------
    field_width = CONFIG["field_width"]; field_height = CONFIG["field_height"]

    crop_x = np.linspace(1, field_width - 1, CONFIG["crop_columns"])
    crop_y = np.linspace(1, field_height - 1, CONFIG["crop_rows"])
    xx, yy = np.meshgrid(crop_x, crop_y)

    return xx, yy

def initialize_crops():
    # ---------- Initialize crop states ----------
    xx, yy = get_crop_locations()
    crop_width = CONFIG["crop_width"]; crop_height = CONFIG["crop_height"]
    crops = []

    for x, y in zip(xx.flatten(), yy.flatten()):
        crops.append({
            "position": [float(x) - crop_width / 2, float(y) - crop_height / 2],
            "size": [crop_width, crop_height],
            "biomass": CONFIG["initial_crop_biomass"],
            "N": 1
        })

    return crops

def consume_crops(grasshoppers, crops):
    # ---------- Crop consumption parameters ----------
    consumption_rate = CONFIG["consumption_rate"]
    time_step = CONFIG["time_step"]

    x = grasshoppers["x"]; y = grasshoppers["y"]

    # ---------- Update remaining crop biomass ----------
    for crop in crops:

        # Skip depleted crops.
        if crop["N"] == 0:
            continue

        crop_x, crop_y = crop["position"]
        crop_width, crop_height = crop["size"]

        # Identify grasshoppers within the crop boundaries.
        inside_crop = (
            (x >= crop_x) & (x < crop_x + crop_width) &
            (y >= crop_y) & (y < crop_y + crop_height)
        )

        # Calculate total consumption during the current time step.
        feeding_agents = np.count_nonzero(inside_crop)
        consumption = feeding_agents * consumption_rate * time_step

        # Reduce crop biomass without allowing negative values.
        crop["biomass"] = max(0.0, crop["biomass"] - consumption)

        # Mark fully consumed crops as depleted.
        if crop["biomass"] <= 1e-12:
            crop["biomass"] = 0.0
            crop["N"] = 0


def apply_periodic_boundaries(x, y):
    # ---------- Periodic field boundaries ----------
    # Agents leaving one side enter from the opposite side.
    field_width = CONFIG["field_width"]; field_height = CONFIG["field_height"]

    x = x % field_width     
    y = y % field_height

    return x, y
