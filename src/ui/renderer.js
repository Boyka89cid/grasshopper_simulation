/*
 * This represents the renderer which
 * will be responsible for taking crop
 * and grasshopper data and drawing it
 * to the browser canvas using d3.js.
 */

// Constants
const STATE_COLORS = {
  solo: "#2e7d32",
  aggressive: "#ef6c00"
};
const FALLBACK_COLOR = "#546e7a";
const MARGIN = 30;

// ---------- State ----------

let domain = [50, 50];
let crops = [];
let frame = { crops: [], grasshoppers: [] };

// ---------- SVG layers (drawn bottom to top) ----------

const svg = d3.select("#view");

const domainRect = svg
  .append("rect")
  .attr("fill", "none")
  .attr("stroke", "#90a4ae")
  .attr("stroke-width", 1);

const cropLayer = svg.append("g").attr("class", "crops");
const grasshopperLayer = svg.append("g").attr("class", "grasshoppers");

const hud = svg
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
  const W = window.innerWidth;
  const H = window.innerHeight;
  const [dw, dh] = domain;

  // Keep the domain's aspect ratio and centre it on screen.
  unit = Math.min((W - 2 * MARGIN) / dw, (H - 2 * MARGIN) / dh);
  const ox = (W - dw * unit) / 2;
  const oy = (H - dh * unit) / 2;

  svg.attr("width", W).attr("height", H).attr("viewBox", `0 0 ${W} ${H}`);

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

      g.append("text")
        .attr("text-anchor", "middle")
        .attr("dominant-baseline", "central")
        .attr("font-family", "system-ui, sans-serif")
        .attr("font-size", 12)
        .attr("fill", "#3e2723")
        .attr("pointer-events", "none");

      return g;
    });

  groups.select("rect")
    .attr("x", (d) => xScale(d.position[0]))
    .attr("y", (d) => yScale(d.position[1] + d.size[1]))
    .attr("width", (d) => d.size[0] * unit)
    .attr("height", (d) => d.size[1] * unit)
    .attr("fill", (d) => {
      const initial = Number(d.initialN) || 0;
      const current = Math.max(0, Number(d.N) || 0);
      const remaining = initial > 0 ? Math.min(current / initial, 1) : 0;
      const alpha = 0.45 * remaining;
      return `rgba(141, 110, 60, ${alpha})`;
    });

  groups.select("text")
    .attr("x", (d) => xScale(d.position[0] + d.size[0] / 2))
    .attr("y", (d) => yScale(d.position[1] + d.size[1] / 2))
    .text((d) => d.N ?? 0);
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
    drawHud();
  });
}

// ---------- Messages ----------

// Check if there are some rectangles renderered
function hasRectangles(list) {
  return list.some((c) => c.position && c.size);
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
      N : crop.N ?? 0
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
      }));
    }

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

// Update all scales and start rendering
updateScales();
scheduleRender();
connect();