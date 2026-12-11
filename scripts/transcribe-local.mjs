#!/usr/bin/env node
// Local offline transcription wrapper around scripts/transcribe-local.py (faster-whisper).
// Usage:
//   npm run transcribe:local -- <input-video-or-audio> [--output out.json] [--model large-v3-turbo] [--language vi]

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(SCRIPT_DIR, "..");
const PY_SCRIPT = join(SCRIPT_DIR, "transcribe-local.py");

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
    "Usage: node scripts/transcribe-local.mjs <input> [--output out.json] [--model large-v3-turbo] [--language vi|en] [--device auto|cuda|cpu]",
  );
  process.exit(args.length === 0 ? 1 : 0);
}

const py = findPython();
const res = spawnSync(py, [PY_SCRIPT, ...args], { stdio: "inherit", cwd: ROOT, windowsHide: true });
process.exitCode = res.status ?? 1;
