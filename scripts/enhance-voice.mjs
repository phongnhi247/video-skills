#!/usr/bin/env node
// Studio-grade AI Voice Polish & Enhancement wrapper around scripts/enhance-voice.py (Resemble Enhance).
// Usage:
//   node scripts/enhance-voice.mjs --input <video-or-audio> [--output out-enhanced.mp4] [--denoise-only]

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(SCRIPT_DIR, "..");
const PY_SCRIPT = join(SCRIPT_DIR, "enhance-voice.py");

function findPython() {
  const candidates = [
    join(ROOT, ".venv", "Scripts", "python.exe"),
    join(ROOT, ".venv", "bin", "python"),
    "python3",
    "python",
  ];
  for (const cmd of candidates) {
    if (cmd.includes("/") || cmd.includes("\\")) {
      if (existsSync(cmd)) return cmd;
    } else {
      const check = spawnSync(cmd, ["--version"], { stdio: "ignore", windowsHide: true });
      if (check.status === 0) return cmd;
    }
  }
  throw new Error("Python not found. Create .venv in the kit root first.");
}

const args = process.argv.slice(2);
if (args.length === 0 || args.includes("--help") || args.includes("-h")) {
  console.log(
    "Usage: node scripts/enhance-voice.mjs --input <file> [--output <dest>] [--denoise-only] [--solver midpoint|rk4|euler] [--nfe 32]",
  );
  process.exit(args.length === 0 ? 1 : 0);
}

const py = findPython();
const res = spawnSync(py, [PY_SCRIPT, ...args], { stdio: "inherit", cwd: ROOT, windowsHide: true });
process.exitCode = res.status ?? 1;
