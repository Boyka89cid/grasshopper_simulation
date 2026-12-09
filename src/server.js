/*
 * Backend for webpage serving and
 * message passing using ZeroMQ and websockets.
 * 
 * (NOTE: In a future iteration, it might be useful
 * to consider using direct websockets,
 * however I'm unsure how performant it is.)
 */

// Imports
import path from 'node:path';
import express from 'express';
import http from "node:http";
import open from "open";
import { spawn } from 'node:child_process';
import { readFile } from "node:fs/promises";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { WebSocketServer } from "ws";
import * as zmq from "zeromq";

// Constants
//const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = dirname(fileURLToPath(import.meta.url));
const HTTP_PORT = Number(process.env.PORT ?? 3000);
const ZMQ_ENDPOINT = process.env.ZMQ_ENDPOINT ?? "tcp://127.0.0.1:5555";

// Set up path resolution
const app = express();
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const projectRoot = path.resolve(__dirname, "..");
const uiDir = path.join(__dirname, "ui");
const d3DistDir = path.join(projectRoot, "node_modules", "d3", "dist");

app.use("/vendor", express.static(d3DistDir));
app.use(express.static(uiDir));

app.get("/", (_req, res) => {
  res.sendFile(path.join(uiDir, "index.html"));
});

// Set up http and ws servers
const httpServer = http.createServer(app);
const wss = new WebSocketServer({ server: httpServer });

// Cached messages so that browsers connecting late still get the current state.
let lastDomain = null;
let lastFrame = null;

function broadcast(text) {
  for (const client of wss.clients) {
    // Only if the client is ready, send the message
    if (client.readyState === 1) client.send(text);
  }
}

// Handle websocket connections
wss.on("connection", (ws) => {
  if (lastDomain) ws.send(lastDomain);
  if (lastFrame) ws.send(lastFrame);
});

// Handle ZeroMQ setup
async function pumpZmq() {
  // Set up a new ZeroMQ subscriber and connect to it
  const sub = new zmq.Subscriber();
  sub.connect(ZMQ_ENDPOINT);
  sub.subscribe();
  console.log(`ZMQ subscribed to ${ZMQ_ENDPOINT}`);

  // Handle waiting for messages
  for await (const [buf] of sub) {
    let msg;
    try {
      msg = JSON.parse(buf.toString("utf8"));
    } catch {
      console.error("Dropping invalid JSON from ZMQ");
      continue;
    }

    // A domain message has a "domain" key. Anything else is treated as a frame.
    const isDomain = "domain" in msg;
    // ---------- Debug incoming crop health ----------
    // if (!isDomain) {
    //   console.log("Received crop health:", msg.crop_health?.slice(0, 5));
    // }
    const envelope = JSON.stringify({
      type: isDomain ? "domain" : "frame",
      payload: msg,
    });
    if (isDomain) {
      lastDomain = envelope;
      lastFrame = null;
    } else {
      lastFrame = envelope;
    }
    broadcast(envelope);
  }
}

// Listen on the http port to serve the webpage
httpServer.listen(HTTP_PORT, () => {
  // Open the webpage in the default browser
  open(`http://localhost:${HTTP_PORT}`);
  console.log(`Open http://localhost:${HTTP_PORT}`);

  // Launch the simulation process
  const sim = spawn("python", ["main.py", "--web"], {
    env: process.env,
    //stdio: "inherit"
  });
  sim.stdout.on("data", (data) => {
    console.log(data.toString());
  });
  sim.stderr.on("data", (data) => {
    console.log("ERROR: ", data.toString());
  });
});

// Start the ZeroMQ handler
pumpZmq().catch((err) => {
  console.error("ZMQ error:", err);
  process.exit(1);
});
