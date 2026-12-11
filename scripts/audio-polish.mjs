#!/usr/bin/env node
// Audio Polish & Offline SFX Pack Generator for herk-edit-kit.
// 1. Generates 6 subtle, studio-grade procedural SFX WAV files in models/sfx/ (100% offline, 0 API cost):
//    - soft-whoosh.wav   (spatial transitions / B-roll slide-in)
//    - damped-tap.wav    (logo / card / badge pop)
//    - dry-click.wav     (UI / list item step)
//    - paper-slide.wav   (document / quote card)
//    - warm-tone.wav     (payoff / positive check)
//    - sub-boom.wav      (subtle 0.0s hook impact)
// 2. When given an input video/audio file (--input <file> [--output <out>]), applies the
//    short-form Voice Polish filter chain via FFmpeg:
//    - 80Hz highpass + 14kHz lowpass (removes room hum/AC rumble)
//    - afftdn noise reduction (-25dB floor)
//    - 3:1 dynamic vocal compressor (levels quiet phrase tails)
//    - EBU R128 loudness normalization to -14 LUFS / -1.5 dBTP (TikTok/Reels/Shorts standard)

import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, extname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(SCRIPT_DIR, "..");
const SFX_DIR = join(ROOT, "models", "sfx");

function writeWavMono16(filePath, samples, sampleRate = 48000) {
  const numSamples = samples.length;
  const dataBytes = numSamples * 2;
  const buf = Buffer.alloc(44 + dataBytes);
  buf.write("RIFF", 0);
  buf.writeUInt32LE(36 + dataBytes, 4);
  buf.write("WAVE", 8);
  buf.write("fmt ", 12);
  buf.writeUInt32LE(16, 16);
  buf.writeUInt16LE(1, 20); // PCM
  buf.writeUInt16LE(1, 22); // Mono
  buf.writeUInt32LE(sampleRate, 24);
  buf.writeUInt32LE(sampleRate * 2, 28);
  buf.writeUInt16LE(2, 32);
  buf.writeUInt16LE(16, 34);
  buf.write("data", 36);
  buf.writeUInt32LE(dataBytes, 40);
  for (let i = 0; i < numSamples; i++) {
    const clamped = Math.max(-1, Math.min(1, samples[i]));
    buf.writeInt16LE(Math.round(clamped * 32767), 44 + i * 2);
  }
  writeFileSync(filePath, buf);
}

// Deterministic PRNG for repeatable procedural audio textures
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function ensureSfxPack(targetDir = SFX_DIR) {
  mkdirSync(targetDir, { recursive: true });
  const sr = 48000;
  const rand = mulberry32(20261026);

  // 1. soft-whoosh.wav (0.28s band-passed air sweep)
  const whooshPath = join(targetDir, "soft-whoosh.wav");
  if (!existsSync(whooshPath)) {
    const len = Math.floor(0.28 * sr);
    const out = new Float32Array(len);
    let lp = 0;
    let bp = 0;
    for (let i = 0; i < len; i++) {
      const t = i / len;
      const env = Math.sin(Math.PI * Math.pow(t, 0.85)) ** 1.6;
      const cutoff = 0.04 + 0.18 * Math.sin(Math.PI * t);
      const white = rand() * 2 - 1;
      lp += cutoff * (white - lp);
      bp += cutoff * (lp - bp);
      out[i] = (lp - bp * 0.6) * env * 0.45;
    }
    writeWavMono16(whooshPath, out, sr);
  }

  // 2. damped-tap.wav (0.09s warm wooden/matte tap for logo/card pop)
  const tapPath = join(targetDir, "damped-tap.wav");
  if (!existsSync(tapPath)) {
    const len = Math.floor(0.09 * sr);
    const out = new Float32Array(len);
    for (let i = 0; i < len; i++) {
      const t = i / sr;
      const freq = 190 * Math.exp(-t * 28) + 85;
      const env = Math.exp(-t * 55);
      const click = (rand() * 2 - 1) * Math.exp(-t * 220) * 0.25;
      out[i] = (Math.sin(2 * Math.PI * freq * t) * env * 0.55) + click;
    }
    writeWavMono16(tapPath, out, sr);
  }

  // 3. dry-click.wav (0.045s crisp UI step click)
  const clickPath = join(targetDir, "dry-click.wav");
  if (!existsSync(clickPath)) {
    const len = Math.floor(0.045 * sr);
    const out = new Float32Array(len);
    for (let i = 0; i < len; i++) {
      const t = i / sr;
      const env = Math.exp(-t * 140);
      out[i] = (Math.sin(2 * Math.PI * 1150 * t) * 0.4 + (rand() * 2 - 1) * 0.25) * env;
    }
    writeWavMono16(clickPath, out, sr);
  }

  // 4. paper-slide.wav (0.22s soft textured friction for document/quote cards)
  const paperPath = join(targetDir, "paper-slide.wav");
  if (!existsSync(paperPath)) {
    const len = Math.floor(0.22 * sr);
    const out = new Float32Array(len);
    let prev = 0;
    for (let i = 0; i < len; i++) {
      const t = i / len;
      const env = Math.sin(Math.PI * t) * Math.exp(-t * 1.4);
      const n = rand() * 2 - 1;
      const hp = n - prev;
      prev = n * 0.82;
      out[i] = hp * env * 0.22;
    }
    writeWavMono16(paperPath, out, sr);
  }

  // 5. warm-tone.wav (0.38s gentle two-harmonic chime for payoff/check)
  const tonePath = join(targetDir, "warm-tone.wav");
  if (!existsSync(tonePath)) {
    const len = Math.floor(0.38 * sr);
    const out = new Float32Array(len);
    for (let i = 0; i < len; i++) {
      const t = i / sr;
      const attack = Math.min(1, t / 0.008);
      const env = attack * Math.exp(-t * 9.5);
      const f1 = Math.sin(2 * Math.PI * 523.25 * t); // C5
      const f2 = Math.sin(2 * Math.PI * 659.25 * t) * 0.65; // E5
      out[i] = (f1 + f2) * env * 0.32;
    }
    writeWavMono16(tonePath, out, sr);
  }

  // 6. sub-boom.wav (0.45s clean low sub-drop for 0.0s hook anchor)
  const subPath = join(targetDir, "sub-boom.wav");
  if (!existsSync(subPath)) {
    const len = Math.floor(0.45 * sr);
    const out = new Float32Array(len);
    let phase = 0;
    for (let i = 0; i < len; i++) {
      const t = i / sr;
      const freq = 48 + 90 * Math.exp(-t * 14);
      phase += (2 * Math.PI * freq) / sr;
      const attack = Math.min(1, t / 0.006);
      const env = attack * Math.exp(-t * 6.5);
      out[i] = Math.sin(phase) * env * 0.55;
    }
    writeWavMono16(subPath, out, sr);
  }

  return {
    dir: targetDir,
    files: ["soft-whoosh.wav", "damped-tap.wav", "dry-click.wav", "paper-slide.wav", "warm-tone.wav", "sub-boom.wav"],
  };
}

export function polishVideoAudio(inputPath, outputPath, { lufs = -14 } = {}) {
  const inAbs = resolve(inputPath);
  if (!existsSync(inAbs)) throw new Error(`Input file not found: ${inAbs}`);
  const ext = extname(inAbs);
  const outAbs = resolve(outputPath ?? inAbs.slice(0, -ext.length) + ".polished" + ext);
  const af = [
    "highpass=f=80",
    "lowpass=f=14000",
    "afftdn=nf=-25",
    "acompressor=threshold=-18dB:ratio=3:attack=5:release=80:makeup=2",
    `loudnorm=I=${Number(lufs)}:TP=-1.5:LRA=11`,
    "aresample=48000",
  ].join(",");

  const res = spawnSync(
    "ffmpeg",
    ["-v", "error", "-y", "-i", inAbs, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", outAbs],
    { encoding: "utf8", windowsHide: true },
  );
  if (res.status !== 0) {
    throw new Error(`ffmpeg audio polish failed: ${res.stderr || res.error?.message}`);
  }
  return outAbs;
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const args = process.argv.slice(2);
  if (args.includes("--help") || args.includes("-h")) {
    console.log("Usage: node scripts/audio-polish.mjs [--ensure-sfx] [--input <video.mp4>] [--output <out.mp4>] [--lufs -14]");
    process.exit(0);
  }
  const get = (flag) => {
    const idx = args.indexOf(`--${flag}`);
    return idx >= 0 ? args[idx + 1] : undefined;
  };
  const sfxInfo = ensureSfxPack(get("sfx-dir") ? resolve(get("sfx-dir")) : SFX_DIR);
  const input = get("input") ?? args.find((a) => !a.startsWith("--"));
  let polished = null;
  if (input && !args.includes("--ensure-sfx")) {
    polished = polishVideoAudio(input, get("output"), { lufs: Number(get("lufs") ?? -14) });
  }
  console.log(JSON.stringify({ ok: true, sfxPack: sfxInfo, polishedVideo: polished }, null, 2));
}
