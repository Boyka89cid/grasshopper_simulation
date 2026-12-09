import json, csv, math, time, zmq
from backend.config import CONFIG, PROJECT_FOLDER
from backend.environment import initialize_crops

def initialize_publisher():
    # ---------- Initialize ZeroMQ publisher ----------
    context = zmq.Context()
    publisher = context.socket(zmq.PUB)
    publisher.bind("tcp://127.0.0.1:5555")

    # Allow the Node.js subscriber to establish its connection.
    time.sleep(1)
    print("ZeroMQ publisher initialized on port 5555")
    return context, publisher

def publish_domain(publisher, crops):
    # ---------- Send initial field configuration ----------
    message = {
        "domain": [CONFIG["field_width"], CONFIG["field_height"]],
        "crops": crops
    }

    publisher.send_json(message)

def publish_grasshopper_state(publisher, frame, crops):
    # -------- Convert simulation frame to renderer format --------
    agents = []
    for agent in frame["agents"]:
        agents.append({
            "position": [agent["x"], agent["y"]],
            "orientation": agent["direction"] % 360,
            "state": agent["state"]
        })
    # ------- Send current agent and crop states --------
    #print("Crop health:", [crop["health"] for crop in frame["crops"]][:5])
    publisher.send_json({
        "grasshoppers": agents,
        "crops": [crop["N"] for crop in frame["crops"]],
        "crop_health": [crop["health"] for crop in frame["crops"]]
        })


def close_publisher(context, publisher):
    # -------- Release ZeroMQ resources --------
    publisher.close(linger=1000)
    context.term()


def record_grasshopper_state(env, grasshoppers, movement_history, crops):
    # -------- Record all agent states --------
    agents = []
    for agent_id in range(CONFIG["number_of_agents"]):
        agents.append({
            "id": agent_id,
            "x": round(float(grasshoppers["x"][agent_id]), 4),
            "y": round(float(grasshoppers["y"][agent_id]), 4),
            "direction": round(math.degrees(grasshoppers["direction"][agent_id]) % 360, 4),
            "state": str(grasshoppers["state"][agent_id])
        })
     # ---------- Record all crop states ----------
    crop_states = []
    for crop_id, crop in enumerate(crops):
        crop_states.append({
            "id": crop_id,
            "biomass": round(crop["biomass"], 8),
            "health": round(crop["health"], 2),
            "N": crop["N"]
        })

    # All agents share the same simulation timestamp.
    movement_history.append({"time": round(float(env.now), 6), "agents": agents, "crops": crop_states})


def save_simulation_data(movement_history):
    # ---------- Create output directory ----------
    output_folder = PROJECT_FOLDER / "output"
    output_folder.mkdir(exist_ok=True)

    # ---------- Prepare simulation output ----------
    data = {
        "simulation_name": CONFIG["simulation_name"],
        "model": "multi_agent_vicsek",
        "number_of_agents": CONFIG["number_of_agents"],
        "field_width": CONFIG["field_width"],
        "field_height": CONFIG["field_height"],
        "time_step": CONFIG["time_step"],
        "direction_unit": "degrees",
        "initial_crop_biomass": CONFIG["initial_crop_biomass"],
        "solo_speed": CONFIG["solo_speed"],
        "aggressive_speed": CONFIG["aggressive_speed"],
        "solo_consumption_rate": CONFIG["solo_consumption_rate"],
        "aggressive_consumption_rate": CONFIG["aggressive_consumption_rate"],
        "solo_noise_amplitude_degrees": CONFIG["solo_noise_amplitude_degrees"],
        "aggression_neighbor_threshold": CONFIG["aggression_neighbor_threshold"],
        "aggression_probability": CONFIG["aggression_probability"],
        "crops": initialize_crops(),
        "frames": movement_history
    }

    # ---------- Save JSON ----------
    output_path = output_folder / "grasshopper_states.json"

    with open(output_path, "w") as f:
        json.dump(data, f, separators=(",", ":"))

    # ---------- Save CSV movement history ----------
    csv_path = output_folder / "movement_history.csv"

    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["step", "time", "id", "x", "y", "direction", "state"])
        writer.writeheader()

        for step, frame in enumerate(movement_history):
            for agent in frame["agents"]:
                writer.writerow({"step": step, "time": frame["time"], **agent})

    print(f"Saved simulation data to {output_path}")
    print(f"Saved movement history to {csv_path}")
