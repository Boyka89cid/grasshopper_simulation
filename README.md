# Single Grasshopper — Vicsek Model (Three.js-ready)

This version keeps the user's procedural SimPy style: JSON configuration, function-based behavior, `yield env.timeout`, and a separate optional Matplotlib `show_live_simulation` function.

##  Setup

The following are required on the `Python` side (assuming an existing Python installation):

```bash
pip install -r requirements.txt
python grasshopper_simulation.py
```

`Node.js` is used for visualization in a web browser.  Install it from [here](https://nodejs.org/en/download).

Then in the root directory of this repository, run:

```
npm i
```

which will install all of the local dependencies required for the server/client.


## Running

To run the grasshopper visualization in the browser, run:

```
npm start
```

which will initialize the webserver and client for passing data to the visualization front-end.

Next run the actual simulation with:

```
python grasshopper_simulation.py
```

TODO: (Eventually change this to just be one command on the node.js side to run the python script)

----

To display the original Python animation, run:

```bash
python grasshopper_simulation.py --visualize
```
