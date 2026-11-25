import random, simpy, json, math, csv, argparse, numpy as np
from pathlib import Path

# open simulation_config.json
PROJECT_FOLDER = Path(__file__).resolve().parent
with open(PROJECT_FOLDER / "simulation_config.json", "r") as f:
    CONFIG = json.load(f)

random.seed(CONFIG["random_seed"])  # Set the random seed for reproducibility.


def record_grasshopper_state(env, grasshopper, movement_history, step, angular_noise):
    # Keep the data separate from Matplotlib so Three.js can read it later.
    movement_history.append({
        "step": step,
        "time": round(env.now, 6),
        "x": grasshopper["x"],
        "y": grasshopper["y"],
        "velocity_x": grasshopper["velocity_x"],
        "velocity_y": grasshopper["velocity_y"],
        "speed": grasshopper["speed"],
        "direction_degrees": math.degrees(grasshopper["direction"]) % 360,
        "angular_noise_degrees": math.degrees(angular_noise)
    })


def run_grasshopper(env, grasshopper, movement_history, stop_event):
    config = CONFIG
    time_step = config["time_step"]
    field_width = config["field_width"]; field_height = config["field_height"]
    noise_amplitude = math.radians(config["noise_amplitude_degrees"])

    for step in range(1, config["number_of_steps"] + 1):
        # Single-agent Vicsek: the average neighbor direction is its own direction.
        average_direction = grasshopper["direction"]

        # Uniform angular noise. Speed stays constant.
        angular_noise = random.uniform(-noise_amplitude / 2, noise_amplitude / 2)
        grasshopper["direction"] = (average_direction + angular_noise) % (2 * math.pi)

        # Calculate the velocity components.
        grasshopper["velocity_x"] = grasshopper["speed"] * math.cos(grasshopper["direction"])
        grasshopper["velocity_y"] = grasshopper["speed"] * math.sin(grasshopper["direction"])

        # Update the grasshopper position.
        next_x = grasshopper["x"] + grasshopper["velocity_x"] * time_step
        next_y = grasshopper["y"] + grasshopper["velocity_y"] * time_step

        # Periodic field boundaries: return on the opposite side of the field.
        grasshopper["x"] = next_x % field_width
        grasshopper["y"] = next_y % field_height

        yield env.timeout(time_step)
        record_grasshopper_state(env, grasshopper, movement_history, step, angular_noise)

    stop_event.succeed()


def save_simulation_data(movement_history):
    output_folder = PROJECT_FOLDER / "output"
    output_folder.mkdir(exist_ok=True)

    # JSON configuration and movement states can be consumed by Three.js.
    data = {
        "simulation_name": CONFIG["simulation_name"],
        "model": "single_agent_vicsek",
        "coordinate_system": "2d_xy",
        "threejs_mapping": {"python_x": "threejs_x", "python_y": "threejs_z", "threejs_y": 0},
        "parameters": CONFIG,
        "states": movement_history
    }

    with open(output_folder / "grasshopper_states.json", "w") as f:
        json.dump(data, f, indent=2)

    with open(output_folder / "movement_history.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=movement_history[0].keys())
        writer.writeheader()
        writer.writerows(movement_history)

    print(f"Saved movement states to {output_folder / 'grasshopper_states.json'}")
    print(f"Saved movement history to {output_folder / 'movement_history.csv'}")


def show_live_simulation(movement_history):
    # Optional Python visualization for one agent only. Not required for Three.js integration.
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    config = CONFIG
    field_width = config["field_width"]; field_height = config["field_height"]
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.set_title(config["simulation_name"], loc="right", fontsize=14)
    ax.set_xlabel("X position (m)"); ax.set_ylabel("Y position (m)")
    ax.set_xlim(0, field_width); ax.set_ylim(0, field_height)
    ax.set_aspect("equal", adjustable="box"); ax.grid(alpha=0.2)

    # ---------- Crop locations ----------
    crop_x = np.linspace(1, field_width - 1, config["crop_columns"])
    crop_y = np.linspace(1, field_height - 1, config["crop_rows"])
    xx, yy = np.meshgrid(crop_x, crop_y)
    ax.scatter(xx, yy, color="#AFCF91", marker="|", s=110, label="Crops")

    # ---------- Grasshopper and movement trail ----------
    trail_line, = ax.plot([], [], color="#B87FA1", linewidth=1.8, label="Movement trail")
    grasshopper_point, = ax.plot([], [], marker="o", color="#357A38", markersize=11, linestyle="None", label="Grasshopper")
    first_state = movement_history[0]
    velocity_arrow = ax.quiver([first_state["x"]], [first_state["y"]],
                               [first_state["velocity_x"]], [first_state["velocity_y"]],
                               angles="xy", scale_units="xy", scale=1, color="black")
    status = ax.text(0.01, 1.02, "", transform=ax.transAxes, fontsize=9)
    ax.legend(loc="upper right")

    def update(frame):
        index = min((frame + 1) * config["steps_per_frame"] - 1, len(movement_history) - 1)
        state = movement_history[index]

        # Don't draw an artificial line across the field at wrapping boundaries.
        trail_x = [config["initial_x"]]; trail_y = [config["initial_y"]]
        previous_x = config["initial_x"]; previous_y = config["initial_y"]
        for item in movement_history[:index + 1]:
            x = item["x"]; y = item["y"]
            if abs(x - previous_x) > field_width / 2 or abs(y - previous_y) > field_height / 2:
                trail_x.append(float("nan")); trail_y.append(float("nan"))
            trail_x.append(x); trail_y.append(y)
            previous_x = x; previous_y = y

        trail_line.set_data(trail_x, trail_y)
        grasshopper_point.set_data([state["x"]], [state["y"]])
        velocity_arrow.set_offsets([[state["x"], state["y"]]])
        velocity_arrow.set_UVC([state["velocity_x"]], [state["velocity_y"]])
        status.set_text(
            f'Time: {state["time"]:.1f} s | Step: {state["step"]}/{config["number_of_steps"]} | '
            f'Speed: {state["speed"]:.2f} m/s | Direction: {state["direction_degrees"]:.1f}°'
        )
        return trail_line, grasshopper_point, velocity_arrow, status

    frame_count = math.ceil(len(movement_history) / config["steps_per_frame"])
    fig._simulation_animation = FuncAnimation(
        fig, update, frames=frame_count, interval=config["milliseconds_per_frame"],
        blit=False, cache_frame_data=False, repeat=False
    )
    plt.show()


# ---------- Initialize simulation ----------
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--visualize", action="store_true", help="Show optional Matplotlib animation")
    args = parser.parse_args()

    env = simpy.Environment()
    direction = math.radians(CONFIG["initial_direction_degrees"])
    grasshopper = {
        "x": CONFIG["initial_x"],
        "y": CONFIG["initial_y"],
        "speed": CONFIG["initial_speed"],
        "direction": direction,
        "velocity_x": CONFIG["initial_speed"] * math.cos(direction),
        "velocity_y": CONFIG["initial_speed"] * math.sin(direction)
    }
    movement_history = []
    stop_event = env.event()

    env.process(run_grasshopper(env, grasshopper, movement_history, stop_event))
    env.run(until=stop_event)
    save_simulation_data(movement_history)
    print(f"Simulation stopped at time {env.now:.2f}. Total steps: {len(movement_history)}")

    if args.visualize:
        show_live_simulation(movement_history)


if __name__ == "__main__":
    main()
