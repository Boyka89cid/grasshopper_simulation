/*
 * This represents the renderer which
 * will be responsible for taking crop
 * and grasshopper data and drawing it
 * to the browser canvas using d3.js.
 */

// Constants
const STATE_COLORS = {
  solo: "#263238",
  aggressive: "#ef6c00"
};
const CROP_LINE_COLOR = "#1565c0";
const FALLBACK_COLOR = "#546e7a";
const MARGIN = 2;
const SIM_PADDING = 0;
const MAX_HISTORY = 500;
const PLOT_GAP = 20;
const PLOT_MARGIN = { top: 12, right: 18, bottom: 20, left: 42 };

// ---------- State ----------

const stateHistory = [];  // History of grasshopper/crop counts with states
let domain = [50, 50];
let crops = [];
let frame = { crops: [], grasshoppers: [] };

// ---------- SVG layers (drawn bottom to top) ----------

// Selected elements
const view = d3.select("#view");
const plotg = d3.select("#plot-grasshoppers");
const plotc = d3.select("#plot-crops");
const simPanel = document.getElementById("simulation-panel");

const domainRect = view
  .append("rect")
  .attr("fill", "none")
  .attr("stroke", "#90a4ae")
  .attr("stroke-width", 1);

const cropLayer = view.append("g").attr("class", "crops");
const grasshopperLayer = view.append("g").attr("class", "grasshoppers");

const hud = view
  .append("text")
  .attr("x", 10)
  .attr("y", 20)
  .attr("font-family", "system-ui, sans-serif")
  .attr("font-size", 13)
  .attr("fill", "#37474f");

// ---------- Scales ----------

let xScale = d3.scaleLinear();
let yScale = d3.scaleLinear();
let unit = 1; // screen pixels per domain unit

/*
 * Recomputes the world-to-screen mapping.
 * Call on resize and when the domain changes.
 */
function updateScales() {
  const rect = view.node().getBoundingClientRect();
  const W = Math.max(rect.width - 2 * SIM_PADDING, 1);
  const H = Math.max(rect.height - 2 * SIM_PADDING, 1);
  const [dw, dh] = domain;

  // Keep the domain's aspect ratio and centre it in the padded area.
  unit = Math.min((W - 2 * MARGIN) / dw, (H - 2 * MARGIN) / dh);
  const ox = (W - dw * unit) / 2;
  const oy = (H - dh * unit) / 2;

  view.attr("width", W).attr("height", H).attr("viewBox", `0 0 ${W} ${H}`);

  // Y is flipped so that the origin sits at the bottom-left.
  xScale = d3.scaleLinear().domain([0, dw]).range([ox, ox + dw * unit]);
  yScale = d3.scaleLinear().domain([0, dh]).range([oy + dh * unit, oy]);
}

// ---------- Drawing ----------

/*
 * Draw the full domain
 */
function drawDomain() {
  const [dw, dh] = domain;
  domainRect
    .attr("x", xScale(0))
    .attr("y", yScale(dh))
    .attr("width", dw * unit)
    .attr("height", dh * unit);
}

/*
 * Draw all crops
 */
function drawCrops() {
  const validCrops = crops.filter(
    (c) =>
      Array.isArray(c.position) &&
      Array.isArray(c.size) &&
      c.position.length >= 2 &&
      c.size.length >= 2,
  );

  const groups = cropLayer
    .selectAll("g.crop")
    .data(validCrops)
    .join((enter) => {
      const g = enter.append("g").attr("class", "crop");

      g.append("rect")
        .attr("stroke", "#5d4037")
        .attr("stroke-width", 1.5);

      // g.append("text")
      //   .attr("text-anchor", "middle")
      //   .attr("dominant-baseline", "central")
      //   .attr("font-family", "system-ui, sans-serif")
      //   .attr("font-size", 12)
      //   .attr("fill", "#3e2723")
      //   .attr("pointer-events", "none");

      return g;
    });

  groups.select("rect")
    .attr("x", (d) => xScale(d.position[0]))
    .attr("y", (d) => yScale(d.position[1] + d.size[1]))
    .attr("width", (d) => d.size[0] * unit)
    .attr("height", (d) => d.size[1] * unit)
    .attr("fill", (d) => {
      const health = Math.max(0, Math.min(100, d.health));

      const colors = [
        "#ffffff", // 0%
        "#fff176", // 1-10%
        "#e9ed65", // 10-20%
        "#d3e653", // 20-30%
        "#b8dc45", // 30-40%
        "#9acd32", // 40-50%
        "#7cba2d", // 50-60%
        "#5da82b", // 60-70%
        "#40952b", // 70-80%
        "#27812a", // 80-90%
        "#146b25"  // 90-100%
      ];
      return colors[Math.ceil(health / 10)];
      // return colors[Math.min(9, Math.floor(health / 10))];
    });

  // groups.select("text")
  //   .attr("x", (d) => xScale(d.position[0] + d.size[0] / 2))
  //   .attr("y", (d) => yScale(d.position[1] + d.size[1] / 2))
  //   .text(d => `${Math.round(d.health ?? 100)}%`);
}

/*
 * Each grasshopper is a group containing a shaft and a head, pointing along +x.
 * The group is translated to the grasshopper's position and rotated.
 * SVG rotation is clockwise on screen, so the angle is negated to give
 * counter-clockwise-positive orientation.
 */
function drawGrasshoppers() {
  grasshopperLayer
    .selectAll("g.arrow")
    .data(frame.grasshoppers)
    .join((enter) => {
      const g = enter.append("g").attr("class", "arrow");
      g.append("line")
        .attr("x1", -4)
        .attr("x2", 2)
        .attr("y1", 0)
        .attr("y2", 0)
        .attr("stroke-width", 1.2)
        .attr("stroke-linecap", "round");
      g.append("polygon").attr("points", "4,0 2,2 2,-2");
      return g;
    })
    .attr(
      "transform",
      (d) =>
        `translate(${xScale(d.position[0])},${yScale(d.position[1])}) rotate(${-d.orientation})`,
    )
    .each(function (d) {
      const color = STATE_COLORS[d.state] ?? FALLBACK_COLOR;
      const g = d3.select(this);
      g.select("line").attr("stroke", color);
      g.select("polygon").attr("fill", color);
    });
}

function addAxisLabels(chart, innerW, innerH, xLabel, yLabel) {
  // ---------- X-axis label ----------
  chart.append("text")
    .attr("x", innerW / 2)
    .attr("y", innerH + 35)
    .attr("text-anchor", "middle")
    .attr("font-size", 12)
    .attr("font-weight", "bold")
    .text(xLabel);

  // ---------- Y-axis label ----------
  chart.append("text")
    .attr("transform", "rotate(-90)")
    .attr("x", -innerH / 2)
    .attr("y", -50)
    .attr("text-anchor", "middle")
    .attr("font-size", 12)
    .attr("font-weight", "bold")
    .text(yLabel);
}

/*
 * Draw all plots
 */
function drawPlots() {
  const keys = ["solo", "aggressive"]; // first = bottom layer, last = top layer

  // Helper for getting an svg node
  const toSvgNode = sel => sel.node().tagName.toLowerCase() === "svg"
    ? sel.node()
    : sel.node().ownerSVGElement;

  // Attaches a ResizeObserver to an SVG that calls render(svg, width, height)
  // whenever the SVG's rendered size changes.
  const attachObserver = (svgNode, render) => {
    if (svgNode.__chartObserver){
      svgNode.__chartObserver.disconnect();
    }

    // Attach a new ResizeObserver
    svgNode.__chartObserver = new ResizeObserver(() => {
      if (!stateHistory || stateHistory.length === 0) return;

      // Compute the bounding rectangle
      const rect = svgNode.getBoundingClientRect();
      const width = Math.max(rect.width, 200);
      const height = Math.max(rect.height, 150);

      // Remove and re-render elements
      const svg = d3.select(svgNode);
      svg.attr("viewBox", `0 0 ${width} ${height}`)
         .attr("preserveAspectRatio", "xMidYMid meet");
      svg.selectAll("*").remove();
      render(svg, width, height);
    });

    // Observe on this node
    svgNode.__chartObserver.observe(svgNode);
  };

  // Stacked area chart (Grasshopper plot)
  attachObserver(toSvgNode(plotg), (svg, width, height) => {
    const margin = { top: 60, right: 30, bottom: 50, left: 70 };
    const g = svg.append("g");

    // Create title text
    g.append("text")
      .attr("class", "chart-title")
      .attr("x", width / 2)
      .attr("y", 30)
      .attr("text-anchor", "middle")
      .attr("font-family", "sans-serif")
      .attr("font-size", 18)
      .attr("font-weight", "bold")
      .text("Grasshopper States Over Time");

    const innerW = width - margin.left - margin.right;
    const innerH = height - margin.top - margin.bottom;

    const data = stateHistory.map((d, i) => ({ index: i, solo: d.solo, aggressive: d.aggressive }));
    const stacked = d3.stack().keys(keys).offset(d3.stackOffsetNone)(data);

    // Rescale
    const x = d3.scaleLinear()
      .domain([0, Math.max(data.length - 1, 1)])
      .range([0, innerW]);

    const yMax = d3.max(stacked, layer => d3.max(layer, d => d[1]));
    const y = d3.scaleLinear()
      .domain([0, yMax])
      .nice()
      .range([innerH, 0]);

    // Create an area
    const area = d3.area()
      .x(d => x(d.data.index))
      .y0(d => y(d[0]))
      .y1(d => y(d[1]))
      .curve(d3.curveMonotoneX);

    const chart = g.append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    chart.append("g")
      .attr("class", "x-axis")
      .attr("transform", `translate(0,${innerH})`)
      .call(d3.axisBottom(x)
        .ticks(Math.min(data.length - 1, Math.max(2, Math.floor(innerW / 80))))
        .tickFormat(d3.format("d")));

    chart.append("g")
      .attr("class", "y-axis")
      .call(d3.axisLeft(y));
    addAxisLabels(chart, innerW, innerH, "Simulation Time Step", "Number of Agents");
    chart.selectAll("path.layer")
      .data(stacked, d => d.key)
      .join("path")
      .attr("class", "layer")
      .attr("fill", d => STATE_COLORS[d.key])
      .attr("opacity", 0.9)
      .attr("d", area);

    // Legend, aggressive listed first to match the visual stack order
    const legend = g.append("g")
      .attr("class", "legend");

    const item = legend.selectAll("g.legend-item")
      .data(keys.slice().reverse())
      .join("g")
      .attr("class", "legend-item")
      .attr("transform", (d, i) => `translate(${i * 110},0)`);

    item.append("rect")
      .attr("width", 14)
      .attr("height", 14)
      .attr("rx", 3)
      .attr("fill", d => STATE_COLORS[d]);

    item.append("text")
      .attr("x", 20)
      .attr("y", 11)
      .attr("font-size", 13)
      .attr("font-family", "sans-serif")
      .text(d => d.charAt(0).toUpperCase() + d.slice(1));
    
    const bbox = legend.node().getBBox();
    legend.attr("transform", `translate(${width / 2 - bbox.width / 2 - bbox.x},44)`);
  });

  // Line chart (Crop plot)
  attachObserver(toSvgNode(plotc), (svg, width, height) => {
    const margin = { top: 60, right: 30, bottom: 50, left: 70 };
    const g = svg.append("g");

    g.append("text")
      .attr("class", "chart-title")
      .attr("x", width / 2)
      .attr("y", 30)
      .attr("text-anchor", "middle")
      .attr("font-family", "sans-serif")
      .attr("font-size", 18)
      .attr("font-weight", "bold")
      .text("Surviving Crops Over Time");

    const innerW = width - margin.left - margin.right;
    const innerH = height - margin.top - margin.bottom;

    // Extract data from the state history
    const data = stateHistory.map((d, i) => ({ index: i, value: d.cropTotal }));

    // Set the x scale
    const x = d3.scaleLinear()
      .domain([0, Math.max(data.length - 1, 1)])
      .range([0, innerW]);

    // Set the y scale
    const y = d3.scaleLinear()
      .domain([0, d3.max(data, d => d.value) || 1])
      .nice()
      .range([innerH, 0]);

    // Plot the line plot
    const line = d3.line()
      .x(d => x(d.index))
      .y(d => y(d.value))
      .curve(d3.curveMonotoneX);

    const chart = g.append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    chart.append("g")
      .attr("class", "x-axis")
      .attr("transform", `translate(0,${innerH})`)
      .call(d3.axisBottom(x)
        .ticks(Math.min(data.length - 1, Math.max(2, Math.floor(innerW / 80))))
        .tickFormat(d3.format("d")));

    chart.append("g")
      .attr("class", "y-axis")
      .call(d3.axisLeft(y));
    addAxisLabels(chart, innerW, innerH, "Simulation Time Step", "Number of Surviving Crops");

    chart.append("path")
      .attr("class", "crop-line")
      .datum(data)
      .attr("fill", "none")
      .attr("stroke", CROP_LINE_COLOR)
      .attr("stroke-width", 2.5)
      .attr("d", line);
  });
}

/*
 * Draw the status display.
 */
function drawHud() {
  hud.text(
    `Domain: ${domain[0]} × ${domain[1]}   Grasshoppers: ${frame.grasshoppers.length}`,
  );
}

// ---------- Render scheduling ----------
// Coalesce bursts of messages into one redraw per animation frame.

let renderScheduled = false;

/*
 * Schedule rendering to draw all things in order
 */
function scheduleRender() {
  if (renderScheduled) return;
  renderScheduled = true;
  requestAnimationFrame(() => {
    renderScheduled = false;
    drawDomain();
    drawCrops(); // crops first, so they sit beneath the grasshoppers
    drawGrasshoppers();
    //drawHud();
    drawPlots();
  });
}

// ---------- Messages ----------

// Check if there are some rectangles renderered
function hasRectangles(list) {
  return list.some((c) => c.position && c.size);
}

/*
 * Record a new history entry with the current
 * simulation state for graphing purposes.
 */
function recordHistory() {
  const counts = { solo: 0, aggressive: 0 };

  // Get the number of solo vs aggressive grasshoppers
  for (const g of frame.grasshoppers) {
    if (g.state === "solo") counts.solo++;
    else if (g.state === "aggressive") counts.aggressive++;
  }

  // Count the total crops
  const cropTotal = crops.reduce((sum, crop) => {
    const n = Number(crop.N);
    return sum + (Number.isFinite(n) ? n : 0);
  }, 0);

  // Only keep MAX_HISTORY number of items
  stateHistory.push({ ...counts, cropTotal });
  if (stateHistory.length > MAX_HISTORY){
    stateHistory.shift();
  }
}

function updateAgentStatistics() {
  // ---------- Calculate agent state percentages ----------
  const totalAgents = frame.grasshoppers.length;
  const aggressiveCount = frame.grasshoppers.filter(agent => agent.state === "aggressive").length;
  const soloCount = totalAgents - aggressiveCount;

  const aggressivePercentage = totalAgents > 0 ? aggressiveCount / totalAgents * 100 : 0;
  const soloPercentage = totalAgents > 0 ? soloCount / totalAgents * 100 : 0;

  // ---------- Update dashboard ----------
  document.getElementById("aggressive-percentage").textContent = `${aggressivePercentage.toFixed(1)}%`;
  document.getElementById("solo-percentage").textContent = `${soloPercentage.toFixed(1)}%`;

  document.getElementById("aggressive-count").textContent = `${aggressiveCount} agents`;
  document.getElementById("solo-count").textContent = `${soloCount} agents`;
}

/*
 * Handle message processing.  Two types of messages
 * are processed:
 *   domain - Setting up the domain size and crops
 *   non-domain - Regular frame updates to each grasshopper and crops
 */
function handleEnvelope(env) {
  // Check that the actual parsed json is an object
  if (!env || typeof env !== "object") return;

  // Extract the payload value
  let payload = env.payload
  

  // Setup message: domain + crop definitions
  if (
    Array.isArray(payload.domain) &&
    Array.isArray(payload.crops)
  ) {
    domain = payload.domain;
    crops = payload.crops.map((crop) => ({
      ...crop,
      initialN: crop.N ?? 0,
      N : crop.N ?? 0,
      health: crop.health ?? 100
    }));
    frame.grasshoppers = [];
    
    updateScales(); // Recalculate scales for the new domain.
    scheduleRender();
    return;
  }

  // Frame message: grasshopper positions + crop counts
  if (Array.isArray(payload.grasshoppers)) {
    // Perform updates in three stages (set existing, then create, then destroy)
    let upi = Math.min(payload.grasshoppers.length, frame.grasshoppers.length);
    for (let i=0; i<upi; i++){
      // Updates
      frame.grasshoppers[i].position[0] = payload.grasshoppers[i].position[0];
      frame.grasshoppers[i].position[1] = payload.grasshoppers[i].position[1];
      frame.grasshoppers[i].orientation = payload.grasshoppers[i].orientation;
      frame.grasshoppers[i].state = payload.grasshoppers[i].state;
    }
    for (let i=upi; i<payload.grasshoppers.length; i++){
      // Create new grasshoppers
      frame.grasshoppers.push(payload.grasshoppers[i]);
    }
    if (frame.grasshoppers.length > payload.grasshoppers.length){
      // Destroy grasshoppers
      frame.grasshoppers.splice(upi - frame.grasshoppers.length);
    }

    // Update crops if included in update
    if (Array.isArray(payload.crops)) {
      crops = crops.map((crop, i) => ({
        ...crop,
        N: payload.crops[i] ?? crop.N,
        health: payload.crop_health?.[i] ?? crop.health
      }));
    }

    const totalHealth = crops.length > 0?
     crops.reduce((sum, crop) => sum + crop.health, 0) / crops.length : 0;
    document.getElementById("total-crop-health").textContent = `${totalHealth.toFixed(1)}%`;

    updateAgentStatistics();
    // Record current state to history buffer
    recordHistory();

    // Update renderer
    scheduleRender();
  }
}

// ---------- WebSocket with auto-reconnect ----------

function connect() {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${protocol}://${location.host}`);

  // Wait for a message from the server
  ws.onmessage = (event) => {
    try {
      handleEnvelope(JSON.parse(event.data));
    } catch (err) {
      console.error("Bad message from server", err);
    }
  };

  ws.onclose = () => setTimeout(connect, 1000);
}

// ---------- Initialization ----------

// Resize handler
window.addEventListener("resize", () => {
  updateScales();
  scheduleRender();
});

// Potentially better: (TODO: Test)
/*new ResizeObserver(() => {
  updateScales();
  scheduleRender();
}).observe(simPanel);*/

// Update all scales and start rendering
updateScales();
scheduleRender();
connect();