import random, simpy, numpy as np, time
from simpy.rt import RealtimeEnvironment
from backend.config import CONFIG
from backend.environment import initialize_crops, consume_crops
from backend.grasshopper import initialize_grasshoppers, move_grasshoppers
from backend.data_manager import record_grasshopper_state, initialize_publisher, publish_domain, publish_grasshopper_state, close_publisher


def run_grasshoppers(env, grasshoppers, crops, movement_history, stop_event, publisher=None):
    # ---------- Simulation parameters ----------
    time_step = CONFIG["time_step"]
    number_of_steps = CONFIG["number_of_steps"]

    # ---------- Record initial agent states at t = 0 ----------
    record_grasshopper_state(env, grasshoppers, movement_history, crops)

    if publisher is not None:
        publish_grasshopper_state(publisher, movement_history[-1], crops)

    # ---------- Multi-agent simulation process ----------
    for step in range(1, number_of_steps + 1):

        # Advance the simulation clock.
        yield env.timeout(time_step)

        # Update all grasshopper agents.
        move_grasshoppers(grasshoppers)

        # Update crop biomass based on grasshopper consumption.
        consume_crops(grasshoppers, crops)

        # Record the current simulation frame.
        record_grasshopper_state(env, grasshoppers, movement_history, crops)

        # Send the current simulation frame to the web renderer.
        if publisher is not None:
            publish_grasshopper_state(publisher, movement_history[-1], crops)
            time.sleep(CONFIG["milliseconds_per_frame"] / 1000)  # Allow the subscriber to process the message.

    # ---------- Terminate simulation ----------
    stop_event.succeed()


def run_simulation(web=False):
    # ---------- Validate simulation parameters ----------
    if CONFIG["number_of_agents"] < 1 or CONFIG["time_step"] <= 0:
        raise ValueError("Invalid number of agents or time step")

    if CONFIG["field_width"] <= 0 or CONFIG["field_height"] <= 0:
        raise ValueError("Invalid field dimensions")

    if CONFIG["interaction_radius"] < 0 or CONFIG["number_of_steps"] < 0:
        raise ValueError("Invalid interaction radius or number of steps")

    if CONFIG["steps_per_frame"] < 1:
        raise ValueError("Invalid steps per frame")

    if CONFIG["initial_crop_biomass"] <= 0 or CONFIG["solo_consumption_rate"] < 0:
        raise ValueError("Invalid crop biomass or consumption rate")

    # ---------- Set random seeds ----------
    random.seed(CONFIG["random_seed"])
    np.random.seed(CONFIG["random_seed"])

    # ---------- Initialize simulation data ----------
    grasshoppers = initialize_grasshoppers()
    crops = initialize_crops()
    #print("Before publishing:", crops[0])
    movement_history = []
    context = None; publisher = None

    try:
        # ---------- Initialize simulation environment ----------
        if web:
            context, publisher = initialize_publisher()
            publish_domain(publisher, crops)
            #print("After publishing:", crops[0])
            env = RealtimeEnvironment(factor=1.0, strict=False)
        else:
            env = simpy.Environment()

        stop_event = env.event()

        # ---------- Register and execute simulation ----------
        env.process(run_grasshoppers(env, grasshoppers, crops, movement_history, stop_event, publisher))
        env.run(until=stop_event)

    finally:
        # ---------- Close ZeroMQ connection ----------
        if publisher is not None:
            close_publisher(context, publisher)

    print(f"Simulation stopped at time {env.now:.2f} s.")
    print(f"Total frames: {len(movement_history)}")
    print(f"Number of agents: {CONFIG['number_of_agents']}")

    return movement_history