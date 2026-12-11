#!/usr/bin/env node
/**
 * Run one of this skill's browser-driven scripts outside the DSH process tree.
 *
 * Why this exists: Chromium cannot start inside the session's process tree --
 * the browser process exits at once with code 0 and writes nothing, so every
 * page check dies with "Chrome exited early (0)". This wrapper sends the same
 * command through a one-shot scheduled task (dsh-run-outside.ps1), which runs
 * in a session of its own where Chrome starts normally.
 *
 * Everything that opens Chrome must go through it:
 *   consistency.mjs, gate.mjs, shoot.mjs, perf.mjs, assets/layout/check.mjs.
 * Pure-Node scripts (copy-lint.mjs, start.mjs, deal.mjs, moments.mjs,
 * photos.mjs, icons.mjs) run normally in the session.
 *
 * Usage, from the project folder:
 *   node <skill>/scripts/dsh-run.mjs consistency.mjs index.html --page service --category "what is sold" --primary "Book a room"
 *   node <skill>/scripts/dsh-run.mjs gate.mjs index.html
 *   node <skill>/scripts/dsh-run.mjs assets/layout/check.mjs --url index.html --sizes 1440x900
 *
 * The script path is resolved against the skill folder, then scripts/.
 */
import { spawn } from 'node:child_process';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url));
const skill = resolve(here, '..');
const [script, ...rest] = process.argv.slice(2);
if (!script) {
  console.error('usage: node scripts/dsh-run.mjs <script.mjs> [args...]');
  process.exit(2);
}
const target = [resolve(skill, script), resolve(here, script)].find((p) => existsSync(p));
if (!target) {
  console.error('no such script: ' + script);
  process.exit(2);
}

// Every argument is quoted so cmd.exe keeps words together; an embedded double
// quote is turned into a single one (cmd has no escape for it).
const quote = (s) => '"' + String(s).replace(/"/g, "'") + '"';
const inner = ['node', quote(target), ...rest.map(quote)].join(' ');
const runner = join(here, 'dsh-run-outside.ps1');
const child = spawn('powershell.exe', [
  '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', runner,
  '-Command', inner, '-WorkDir', process.cwd(), '-TimeoutSeconds', '900',
], { stdio: 'inherit' });
child.on('error', (e) => { console.error('runner failed: ' + e.message); process.exit(1); });
child.on('exit', (code) => process.exit(code ?? 1));
