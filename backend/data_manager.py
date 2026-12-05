import json, csv, math
from backend.config import CONFIG, PROJECT_FOLDER

def record_grasshopper_state(env, grasshoppers, movement_history):
    # ---------- Record all agent states ----------
    agents = []

    for agent_id in range(CONFIG["number_of_agents"]):
        agents.append({
            "id": agent_id,
            "x": round(float(grasshoppers["x"][agent_id]), 4),
            "y": round(float(grasshoppers["y"][agent_id]), 4),
            "direction": round(math.degrees(grasshoppers["direction"][agent_id]) % 360, 4)
        })

    # All agents share the same simulation timestamp.
    movement_history.append({"time": round(float(env.now), 6), "agents": agents})


def save_simulation_data(movement_history):
    # ---------- Create output directory ----------
    output_folder = PROJECT_FOLDER / "output"
    output_folder.mkdir(exist_ok=True)

    # ---------- Prepare visualization data for Three.js ----------
    # Python (x, y) maps to Three.js (x, 0, y).
    data = {
        "simulation_name": CONFIG["simulation_name"],
        "model": "multi_agent_vicsek",
        "number_of_agents": CONFIG["number_of_agents"],
        "field_width": CONFIG["field_width"],
        "field_height": CONFIG["field_height"],
        "time_step": CONFIG["time_step"],
        "direction_unit": "degrees",
        "frames": movement_history
    }

    # ---------- Save JSON ----------
    output_path = output_folder / "grasshopper_states.json"

    with open(output_path, "w") as f:
        json.dump(data, f, separators=(",", ":"))

    # ---------- Save CSV movement history ----------
    csv_path = output_folder / "movement_history.csv"

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["step", "time", "id", "x", "y", "direction"])
        writer.writeheader()

        for step, frame in enumerate(movement_history):
            for agent in frame["agents"]:
                writer.writerow({"step": step, "time": frame["time"], **agent})

    print(f"Saved simulation data to {output_path}")
    print(f"Saved movement history to {csv_path}")
