
# Grasshopper Simulation — Multi-Agent Vicsek Model

A two-dimensional agent-based simulation of collective grasshopper movement, local interactions, and crop consumption in an agricultural field.

The simulation is implemented in Python using SimPy, NumPy, and SciPy. A browser-based visualization is implemented using Node.js and D3.js, with real-time communication through ZeroMQ and WebSockets.

## Simulation Model

### 1. Grasshopper Initialization

Each grasshopper is represented by:

- Unique agent ID
- Position (x, y)
- Direction of movement
- Constant movement speed

Grasshoppers are initially distributed randomly throughout the field with randomly assigned movement directions. A fixed random seed ensures reproducibility.

### 2. Local Interaction and Direction Update

Collective movement is based on the Vicsek model [1].

At every simulation time step, each grasshopper identifies neighboring agents within a specified interaction radius.

$$
\mathcal{N}_i(t) =
\{j : d_{ij}(t) \leq r\}
$$

where:

- $i$ represents the current grasshopper.
- $j$ represents a neighboring grasshopper.
- $d_{ij}$ is the distance between agents under periodic boundary conditions.
- $r$ is the interaction radius.

A periodic KD-tree is used to efficiently identify neighboring agents, including the current agent itself.

The average direction of neighboring agents is calculated using the circular mean:

$$
\bar{\theta}_i(t) =
\operatorname{atan2}
\left(
\sum_{j \in \mathcal{N}_i(t)} \sin\theta_j(t),
\sum_{j \in \mathcal{N}_i(t)} \cos\theta_j(t)
\right)
$$

The direction of each grasshopper is then updated as:

$$
\theta_i(t+\Delta t) =
\left(\bar{\theta}_i(t)+\eta_i(t)\right)
\bmod 2\pi
$$

where $\eta_i(t)$ represents uniformly distributed angular noise:

$$
\eta_i(t) \sim
U\left(-\frac{\eta}{2},\frac{\eta}{2}\right)
$$

All grasshopper directions are calculated using the previous simulation state to ensure synchronous updates.

### 3. Position Update

Each grasshopper moves at a constant speed using its updated direction.

$$
x_i(t+\Delta t) =
x_i(t)+v\Delta t\cos\theta_i(t+\Delta t)
$$

$$
y_i(t+\Delta t) =
y_i(t)+v\Delta t\sin\theta_i(t+\Delta t)
$$

where:

- $v$ is the movement speed.
- $\Delta t$ is the simulation time step.
- $\theta_i$ is the updated movement direction.

### 4. Periodic Boundary Conditions

The simulation uses periodic boundary conditions.

Grasshoppers leaving one side of the field re-enter from the opposite side.

$$
x_i = x_i \bmod W
$$

$$
y_i = y_i \bmod H
$$

where $W$ and $H$ represent the field width and height, respectively.

Periodic boundaries are also considered during neighbor identification.

### 5. Crop Initialization

Crops are distributed uniformly across the agricultural field in a rectangular grid.

Each crop is represented by:

- Position
- Width and height
- Remaining biomass
- Availability state (N)

Each crop starts with an initial biomass specified in `simulation_config.json`.

### 6. Crop Consumption and Depletion

Crop consumption is evaluated after every grasshopper movement update.

A grasshopper can consume crop biomass when its position lies within the rectangular area occupied by a crop.

For a crop located at $(x_c,y_c)$ with width $w_c$ and height $h_c$, the feeding condition is:

$$
x_c \leq x_i \leq x_c+w_c
$$

$$
y_c \leq y_i \leq y_c+h_c
$$

The number of grasshoppers occupying crop $c$ at time $t$ is denoted by $n_c(t)$.

The remaining crop biomass is updated according to:

$$
B_c(t+\Delta t) =
\max\left(0,B_c(t)-n_c(t)q\Delta t\right)
$$

where:

- $B_c(t)$ is the remaining crop biomass.
- $n_c(t)$ is the number of feeding grasshoppers.
- $q$ is the consumption rate per grasshopper per unit time.
- $\Delta t$ is the simulation time step.

The maximum function prevents crop biomass from becoming negative.

The crop availability state is defined as:

$$
N_c(t)=
\begin{cases}
1, & B_c(t)>0 \\
0, & B_c(t)=0
\end{cases}
$$

In the browser visualization:

- 1 indicates that crop biomass remains available.
- 0 indicates that the crop has been completely depleted.

Crop biomass is recorded continuously, while the visualization currently displays binary crop availability.

Crop consumption does not currently alter grasshopper speed or direction.

### 7. Simulation Update Sequence

At every simulation time step:

1. Advance the simulation clock.
2. Identify neighboring grasshoppers.
3. Calculate average neighboring directions.
4. Apply angular noise and update agent directions.
5. Update all grasshopper positions.
6. Apply periodic boundary conditions.
7. Calculate crop consumption and update remaining biomass.
8. Record grasshopper and crop states.
9. Publish the updated states to the browser when web visualization is enabled.

## Simulation Parameters

All configurable parameters are stored in `simulation_config.json`.

| Parameter | Default value |
| --- | ---: |
| Random seed | 42 |
| Number of grasshoppers | 1000 |
| Field width | 30 m |
| Field height | 20 m |
| Crop rows | 8 |
| Crop columns | 12 |
| Total crops | 96 |
| Crop width | 0.5 m |
| Crop height | 0.5 m |
| Initial crop biomass | 1.0 unit |
| Consumption rate | 0.1 units/s/agent |
| Movement speed | 1.5 m/s |
| Interaction radius | 1.0 m |
| Angular noise amplitude | 30 degrees |
| Simulation time step | 0.1 s |
| Number of simulation steps | 400 |
| Total simulation duration | 40 s |

The current movement and consumption parameters are provisional modeling assumptions and have not yet been calibrated against biological observations.

## Project Structure

```text
grasshopper_simulation/
├── backend/
│   ├── config.py
│   ├── data_manager.py
│   ├── environment.py
│   ├── grasshopper.py
│   ├── simulation.py
│   └── visualization.py
├── output/
├── src/
│   ├── ui/
│   └── server.js
├── main.py
├── simulation_config.json
├── requirements.txt
├── package.json
├── package-lock.json
├── README.md
├── LICENSE.txt
└── .gitignore
```

## Setup

### Python Dependencies

Install the required Python packages:

```bash
pip install -r requirements.txt
```

### Node.js Dependencies

Install Node.js from:

https://nodejs.org/en/download

Then, from the root directory of the repository, run:

```bash
npm install
```

## Running the Simulation

### Without Visualization

```bash
python main.py
```

### Browser Visualization

In the first terminal, start the Node.js server:

```bash
npm start
```

The browser visualization is available at:

http://localhost:3000

In a second terminal, run:

```bash
python main.py --web
```

The Python simulation publishes grasshopper and crop states through ZeroMQ on port 5555. The Node.js server receives these messages and forwards them to the browser through WebSockets.

### Matplotlib Visualization

To display the original Python animation:

```bash
python main.py --visualize
```

## Simulation Output

Simulation results are exported to the `output/` directory.

The generated output includes grasshopper movement history and recorded crop states.

Generated simulation output is excluded from Git version control.

## Current Limitations

- Grasshopper movement speed is constant.
- Interactions are based on local directional alignment.
- Explicit collision avoidance is not implemented.
- Crop attraction and food-seeking behavior are not implemented.
- Crop consumption does not affect agent movement.
- Crop regeneration is not implemented.
- Biological calibration of movement and consumption parameters is pending.

## References

[1] Vicsek, T., Czirók, A., Ben-Jacob, E., Cohen, I., and Shochet, O. (1995).
Novel Type of Phase Transition in a System of Self-Driven Particles.
Physical Review Letters, 75(6), 1226–1229.
https://doi.org/10.1103/PhysRevLett.75.1226