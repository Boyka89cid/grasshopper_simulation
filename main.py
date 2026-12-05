import argparse
from backend.simulation import run_simulation
from backend.data_manager import save_simulation_data
from backend.visualization import show_live_simulation

def main():
    # ---------- Command-line arguments ----------
    parser = argparse.ArgumentParser()
    parser.add_argument("--visualize", action="store_true", help="Visualize all grasshopper agents")
    parser.add_argument("--web", action="store_true", help="Stream agents to the web renderer")
    args = parser.parse_args()

    # ---------- Run and export simulation ----------
    movement_history = run_simulation(web=args.web)
    save_simulation_data(movement_history)

    # ---------- Optional visualization ----------
    if args.visualize:
        show_live_simulation(movement_history)


if __name__ == "__main__":
    main()
