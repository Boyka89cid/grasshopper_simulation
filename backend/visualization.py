import math, numpy as np
from backend.config import CONFIG
from backend.environment import get_crop_locations


def show_live_simulation(movement_history):
    # ---------- Optional Python visualization ----------
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

    config = CONFIG
    field_width = config["field_width"]; field_height = config["field_height"]

    fig, ax = plt.subplots(figsize=(12, 8))

    ax.set_title(config["simulation_name"])
    ax.set_xlabel("X position (m)"); ax.set_ylabel("Y position (m)")
    ax.set_xlim(0, field_width); ax.set_ylim(0, field_height)
    ax.set_aspect("equal", adjustable="box"); ax.grid(alpha=0.2)

    # ---------- Crop locations ----------
    xx, yy = get_crop_locations()
    ax.scatter(xx, yy, color="#AFCF91", marker="|", s=110, label="Crops")

    # ---------- Initial grasshopper states ----------
    agents = movement_history[0]["agents"]

    x = np.array([agent["x"] for agent in agents])
    y = np.array([agent["y"] for agent in agents])
    direction = np.radians([agent["direction"] for agent in agents])

    # Display all grasshoppers as directional arrows.
    grasshopper_arrows = ax.quiver(
        x, y, np.cos(direction), np.sin(direction),
        angles="xy", scale_units="xy", scale=4,
        color="#357A38", width=0.002, label="Grasshoppers"
    )

    # ---------- Single-agent movement trail ----------
    trail_label = "Movement trail" if len(agents) == 1 else "_nolegend_"
    trail_line, = ax.plot([], [], color="#B87FA1", linewidth=1.8, label=trail_label)

    status = ax.text(0.01, 0.98, "", transform=ax.transAxes, verticalalignment="top", fontsize=10)
    ax.legend(loc="upper right")

    # ---------- Update visualization frame ----------
    def update(frame):
        index = min(frame * config["steps_per_frame"], len(movement_history) - 1)
        state = movement_history[index]
        agents = state["agents"]

        x = np.array([agent["x"] for agent in agents])
        y = np.array([agent["y"] for agent in agents])
        direction = np.radians([agent["direction"] for agent in agents])

        # Update positions and directions of all agents.
        grasshopper_arrows.set_offsets(np.column_stack((x, y)))
        grasshopper_arrows.set_UVC(np.cos(direction), np.sin(direction))

        # Display movement trail for single-agent simulation.
        if len(agents) == 1:
            trail_x = []; trail_y = []

            for item in movement_history[:index + 1]:
                agent = item["agents"][0]
                px = agent["x"]; py = agent["y"]

                # Break the trail at periodic boundaries.
                if trail_x and (
                    abs(px - trail_x[-1]) > field_width / 2
                    or abs(py - trail_y[-1]) > field_height / 2
                ):
                    trail_x.append(float("nan"))
                    trail_y.append(float("nan"))

                trail_x.append(px); trail_y.append(py)

            trail_line.set_data(trail_x, trail_y)

        # Update simulation information.
        status.set_text(f'Time: {state["time"]:.1f} s | Agents: {len(agents)} | Frame: {index}')

        return grasshopper_arrows, trail_line, status

    # ---------- Create animation ----------
    frame_count = math.ceil((len(movement_history) - 1) / config["steps_per_frame"]) + 1

    fig._simulation_animation = FuncAnimation(
        fig, update, frames=frame_count,
        interval=config["milliseconds_per_frame"],
        blit=False, cache_frame_data=False, repeat=False
    )

    plt.show()
