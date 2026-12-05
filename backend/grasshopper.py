import random, math, numpy as np
from scipy.spatial import cKDTree
from backend.config import CONFIG
from backend.environment import apply_periodic_boundaries


def initialize_grasshoppers():
    # ---------- Initialize grasshopper agents ----------
    config = CONFIG
    number_of_agents = config["number_of_agents"]

    # Each array index represents a unique grasshopper ID.
    grasshoppers = {
        "x": np.random.uniform(0, config["field_width"], number_of_agents),
        "y": np.random.uniform(0, config["field_height"], number_of_agents),
        "direction": np.random.uniform(0, 2 * math.pi, number_of_agents),
        "speed": config["speed"]
    }

    # Preserve initial conditions for single-agent simulation.
    if number_of_agents == 1:
        grasshoppers["x"][0] = config["initial_x"]
        grasshoppers["y"][0] = config["initial_y"]
        grasshoppers["direction"][0] = math.radians(config["initial_direction_degrees"])

    return grasshoppers


def find_neighbors(grasshoppers):
    # ---------- Spatial neighbor detection ----------
    field_width = CONFIG["field_width"]; field_height = CONFIG["field_height"]
    interaction_radius = CONFIG["interaction_radius"]

    # Combine X and Y coordinates into an N x 2 array.
    positions = np.column_stack((grasshoppers["x"], grasshoppers["y"]))

    # Construct KD-tree with periodic boundary conditions.
    tree = cKDTree(positions, boxsize=[field_width, field_height])

    # Find neighboring agents within the interaction radius.
    neighbors = tree.query_ball_point(positions, r=interaction_radius)

    return neighbors


def update_direction(grasshoppers, neighbors):
    # ---------- Vicsek directional alignment ----------
    noise_amplitude = math.radians(CONFIG["noise_amplitude_degrees"])

    # Preserve previous directions for simultaneous updates.
    old_direction = grasshoppers["direction"].copy()
    new_direction = np.empty_like(old_direction)

    for agent_id, nearby_agents in enumerate(neighbors):

        # Calculate the circular mean of neighboring directions.
        average_direction = math.atan2(
            np.sin(old_direction[nearby_agents]).sum(),
            np.cos(old_direction[nearby_agents]).sum()
        )

        # Generate individual angular noise.
        angular_noise = random.uniform(-noise_amplitude / 2, noise_amplitude / 2)

        new_direction[agent_id] = (average_direction + angular_noise) % (2 * math.pi)

    # Update all directions simultaneously.
    grasshoppers["direction"] = new_direction


def update_velocity(grasshoppers):
    # ---------- Calculate velocity components ----------
    speed = grasshoppers["speed"]
    direction = grasshoppers["direction"]

    velocity_x = speed * np.cos(direction)
    velocity_y = speed * np.sin(direction)

    return velocity_x, velocity_y


def update_position(grasshoppers, velocity_x, velocity_y):
    # ---------- Update grasshopper positions ----------
    time_step = CONFIG["time_step"]

    next_x = grasshoppers["x"] + velocity_x * time_step
    next_y = grasshoppers["y"] + velocity_y * time_step

    # Apply periodic boundaries to all agents.
    grasshoppers["x"], grasshoppers["y"] = apply_periodic_boundaries(next_x, next_y)


def move_grasshoppers(grasshoppers):
    # ---------- Complete movement update ----------
    neighbors = find_neighbors(grasshoppers)
    update_direction(grasshoppers, neighbors)
    velocity_x, velocity_y = update_velocity(grasshoppers)
    update_position(grasshoppers, velocity_x, velocity_y)
