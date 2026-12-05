import random, simpy, numpy as np
from backend.config import CONFIG
from backend.grasshopper import initialize_grasshoppers, move_grasshoppers
from backend.data_manager import record_grasshopper_state


def run_grasshoppers(env, grasshoppers, movement_history, stop_event):
    # ---------- Simulation parameters ----------
    time_step = CONFIG["time_step"]
    number_of_steps = CONFIG["number_of_steps"]

    # Record initial agent states at t = 0.
    record_grasshopper_state(env, grasshoppers, movement_history)

    # ---------- Multi-agent simulation process ----------
    for step in range(1, number_of_steps + 1):

        # Advance the simulation clock.
        yield env.timeout(time_step)

        # Update all grasshopper agents.
        move_grasshoppers(grasshoppers)

        # Record the current simulation frame.
        record_grasshopper_state(env, grasshoppers, movement_history)

    # ---------- Terminate simulation ----------
    stop_event.succeed()


def run_simulation():
    # ---------- Validate simulation parameters ----------
    if CONFIG["number_of_agents"] < 1 or CONFIG["time_step"] <= 0:
        raise ValueError("Invalid number of agents or time step")

    if CONFIG["field_width"] <= 0 or CONFIG["field_height"] <= 0:
        raise ValueError("Invalid field dimensions")

    if CONFIG["interaction_radius"] < 0 or CONFIG["number_of_steps"] < 0:
        raise ValueError("Invalid interaction radius or number of steps")

    if CONFIG["steps_per_frame"] < 1:
        raise ValueError("Invalid steps per frame")

    # ---------- Set random seeds ----------
    random.seed(CONFIG["random_seed"])
    np.random.seed(CONFIG["random_seed"])

    # ---------- Initialize simulation ----------
    env = simpy.Environment()
    grasshoppers = initialize_grasshoppers()
    movement_history = []
    stop_event = env.event()

    # ---------- Register and execute simulation ----------
    env.process(run_grasshoppers(env, grasshoppers, movement_history, stop_event))
    env.run(until=stop_event)

    print(f"Simulation stopped at time {env.now:.2f} s.")
    print(f"Total frames: {len(movement_history)}")
    print(f"Number of agents: {CONFIG['number_of_agents']}")

    return movement_history
