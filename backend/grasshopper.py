import random, math, numpy as np
from scipy.spatial import cKDTree
from backend.config import CONFIG
from backend.environment import apply_periodic_boundaries


def initialize_grasshoppers():
    # -------- Initialize grasshopper agents ---------
    config = CONFIG
    number_of_agents = config["number_of_agents"]

    # Each array index represents a unique grasshopper ID.
    grasshoppers = {
        "x": np.random.uniform(0, config["field_width"], number_of_agents),
        "y": np.random.uniform(0, config["field_height"], number_of_agents),
        "direction": np.random.uniform(0, 2 * math.pi, number_of_agents),
        "state": np.full(number_of_agents, "solo", dtype="<U10")
    }

    # Preserve initial conditions for single-agent simulation.
    if number_of_agents == 1:
        grasshoppers["x"][0] = config["initial_x"]
        grasshoppers["y"][0] = config["initial_y"]
        grasshoppers["direction"][0] = math.radians(config["initial_direction_degrees"])

    return grasshoppers


def update_grasshopper_states(grasshoppers, neighbors):
    # ---------- Phase transformation parameters ----------
    aggression_threshold = CONFIG["aggression_neighbor_threshold"]
    aggression_probability = CONFIG["aggression_probability"]
    solo_threshold = CONFIG["solo_neighbor_threshold"]
    solo_probability = CONFIG["solo_probability"]

    # Preserve previous states for simultaneous updates.
    old_state = grasshoppers["state"].copy()
    # -------- Permanent solo-to-aggressive transformation --------
    for agent_id, nearby_agents in enumerate(neighbors):

        # Exclude the current agent from its neighbor count.
        neighbor_count = len(nearby_agents) - 1

        if old_state[agent_id] == "solo":
            # Transform grasshopper into aggressive locust.
            if neighbor_count > aggression_threshold and random.random() < aggression_probability:
                grasshoppers["state"][agent_id] = "aggressive"

        else:
            # Count aggressive neighbors, excluding the current agent.
            aggressive_count = np.count_nonzero(old_state[nearby_agents] == "aggressive") - 1
            # Transform isolated locust back into solo grasshopper.
            if aggressive_count < solo_threshold and random.random() < solo_probability:
                grasshoppers["state"][agent_id] = "solo"


def find_neighbors(grasshoppers):
    # ------- Spatial neighbor detection -------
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
      # ---------- State-dependent directional updates ----------
    solo_noise = math.radians(CONFIG["solo_noise_amplitude_degrees"])
    aggressive_noise = math.radians(CONFIG["noise_amplitude_degrees"])

    # Preserve previous directions for simultaneous updates.
    old_direction = grasshoppers["direction"].copy()
    new_direction = np.empty_like(old_direction)

    for agent_id, nearby_agents in enumerate(neighbors):

        # Solo grasshopper: random movement without alignment.
        if grasshoppers["state"][agent_id] == "solo":
            angular_noise = random.uniform(-solo_noise / 2, solo_noise / 2)
            new_direction[agent_id] = (old_direction[agent_id] + angular_noise) % (2 * math.pi)
        else:
            # Aggressive locust: Vicsek directional alignment.   
            # Calculate the circular mean of neighboring directions.             
            average_direction = math.atan2(
                np.sin(old_direction[nearby_agents]).sum(),
                np.cos(old_direction[nearby_agents]).sum()
            )

            # Generate individual angular noise.
            angular_noise = random.uniform(-aggressive_noise / 2, aggressive_noise / 2)
            new_direction[agent_id] = (average_direction + angular_noise) % (2 * math.pi)

    # Update all directions simultaneously.
    grasshoppers["direction"] = new_direction


def update_velocity(grasshoppers): # Calculate velocity components
    # --------- State-dependent movement speed ---------
    solo_speed = CONFIG["solo_speed"]
    aggressive_speed = CONFIG["aggressive_speed"]
    speed = np.where(grasshoppers["state"] == "aggressive", aggressive_speed, solo_speed)
    direction = grasshoppers["direction"]

    # --------- Calculate velocity components ---------
    velocity_x = speed * np.cos(direction)
    velocity_y = speed * np.sin(direction)

    return velocity_x, velocity_y


def update_position(grasshoppers, velocity_x, velocity_y):
    # -------- Update grasshopper positions --------
    time_step = CONFIG["time_step"]

    next_x = grasshoppers["x"] + velocity_x * time_step
    next_y = grasshoppers["y"] + velocity_y * time_step

    # Apply periodic boundaries to all agents.
    grasshoppers["x"], grasshoppers["y"] = apply_periodic_boundaries(next_x, next_y)


def move_grasshoppers(grasshoppers):
    # -------- Complete movement update --------
    neighbors = find_neighbors(grasshoppers)
    update_grasshopper_states(grasshoppers, neighbors)
    update_direction(grasshoppers, neighbors)
    velocity_x, velocity_y = update_velocity(grasshoppers)
    update_position(grasshoppers, velocity_x, velocity_y)
