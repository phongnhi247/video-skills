#!/usr/bin/env node
// Lyric alignment wrapper around scripts/align-lyrics.py (faster-whisper + known lyrics).
// Usage:
//   npm run align:lyrics -- <song.mp3> --lyrics <lyrics.docx|lyrics.txt> --out-dir <dir> [--model large-v3-turbo] [--language vi] [--reuse-whisper]

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(SCRIPT_DIR, "..");
const PY_SCRIPT = join(SCRIPT_DIR, "align-lyrics.py");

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
    "Usage: node scripts/align-lyrics.mjs <song> --lyrics <lyrics.docx|txt> --out-dir <dir> [--model large-v3-turbo] [--language vi] [--device auto|cuda|cpu] [--extract-only] [--reuse-whisper]",
  );
  process.exit(args.length === 0 ? 1 : 0);
}

const py = findPython();
const res = spawnSync(py, [PY_SCRIPT, ...args], { stdio: "inherit", cwd: ROOT, windowsHide: true });
process.exitCode = res.status ?? 1;
