#!/usr/bin/env node
// Claude Code hook: when screens changed in this session, send Claude back once if it
// tries to finish without fresh desktop and phone screenshots.
//
// SessionStart records the Git state. Stop compares against it, so changes that were
// already there, and commits pulled in from the default branch, do not count.
// The check never blocks the same set of changes twice, and any failure lets Claude finish.
// Node is used, not Python, because "node" is the same command on Windows, macOS, and Linux.

import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const SCREEN_FILE = /\.(tsx|jsx|vue|svelte|astro|html|css|scss|sass|less)$/i;
const NOT_A_SCREEN = /(^|\/)(node_modules|dist|build|coverage|tests?|__tests__|e2e)\/|\.(test|spec|stories)\.[^/]+$/i;
const SCREENSHOT_FOLDERS = ['.design-check', '.playwright-mcp'];
const SIZES = { desktop: [1440, 900], phone: [390, 844] };

function git(cwd, ...args) {
  return execFileSync('git', ['--no-optional-locks', '-C', cwd, ...args], {
    encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'], maxBuffer: 64 * 1024 * 1024,
  });
}

function tryGit(cwd, ...args) {
  try { return git(cwd, ...args); } catch { return ''; }
}

const isScreen = file => SCREEN_FILE.test(file) && !NOT_A_SCREEN.test(file);
const splitNul = text => text.split('\0').filter(Boolean);

function fingerprint(root, file) {
  try {
    return createHash('sha256').update(fs.readFileSync(path.join(root, file))).digest('hex');
  } catch {
    return 'deleted';
  }
}

function uncommittedScreens(root) {
  const files = splitNul(git(root, 'status', '--porcelain', '-z', '--no-renames', '--untracked-files=all'))
    .map(line => line.slice(3)).filter(isScreen);
  return Object.fromEntries(files.map(file => [file, fingerprint(root, file)]));
}

function committedScreens(root, start) {
  const head = tryGit(root, 'rev-parse', '--verify', '-q', 'HEAD').trim();
  if (!head || head === start.head) return [];
  const known = [start.head, ...['origin/HEAD', 'origin/main', 'origin/master']
    .map(ref => tryGit(root, 'rev-parse', '--verify', '-q', `${ref}^{commit}`).trim())].filter(Boolean);
  const touched = splitNul(git(root, 'log', '-z', '--name-only', '--no-renames', '--format=', 'HEAD', '--not', ...known));
  // A file that was changed and then put back is not a change.
  const differs = start.head
    ? new Set(splitNul(git(root, 'diff', '-z', '--name-only', '--no-renames', start.head)))
    : new Set(touched);
  return touched.map(file => file.replace(/^\n+/, '')).filter(file => isScreen(file) && differs.has(file));
}

function changedScreens(start) {
  const { root } = start;
  const now = uncommittedScreens(root);
  for (const file of committedScreens(root, start)) now[file] ??= fingerprint(root, file);
  return Object.entries(now).filter(([file, hash]) => start.files[file] !== hash).sort();
}

function imageSize(file) {
  const data = fs.readFileSync(file);
  if (data.length > 24 && data.toString('latin1', 1, 4) === 'PNG') {
    return [data.readUInt32BE(16), data.readUInt32BE(20)];
  }
  if (data.length > 4 && data.readUInt16BE(0) === 0xffd8) {
    for (let at = 2; at + 9 < data.length;) {
      const marker = data[at + 1];
      if (marker >= 0xc0 && marker <= 0xcf && ![0xc4, 0xc8, 0xcc].includes(marker)) {
        return [data.readUInt16BE(at + 7), data.readUInt16BE(at + 5)];
      }
      at += 2 + data.readUInt16BE(at + 2);
    }
  }
  return null;
}

// Screenshots taken at 1x, 2x, or 3x pixel density all count.
const matches = ([width, height], [w, h]) => [1, 2, 3].some(scale => width === w * scale && height >= h * scale);

function missingSizes(start, changes) {
  const modified = changes.map(([file]) => {
    try { return fs.statSync(path.join(start.root, file)).mtimeMs; } catch { return 0; }
  });
  const newestChange = Math.max(0, ...modified);
  const missing = new Set(Object.keys(SIZES));
  for (const base of new Set([start.root, start.cwd])) {
    for (const folder of SCREENSHOT_FOLDERS) {
      let names = [];
      try { names = fs.readdirSync(path.join(base, folder), { recursive: true }); } catch { continue; }
      for (const name of names.filter(entry => /\.(png|jpe?g)$/i.test(entry))) {
        try {
          const file = path.join(base, folder, name);
          if (fs.statSync(file).mtimeMs < newestChange) continue;
          const size = imageSize(file);
          for (const label of size ? [...missing] : []) if (matches(size, SIZES[label])) missing.delete(label);
        } catch { /* an unreadable image is not evidence */ }
      }
    }
  }
  return [...missing];
}

function stateFile(sessionId) {
  const folder = path.join(process.env.CLAUDE_PLUGIN_DATA || path.join(os.tmpdir(), 'workflow-first-app-ui'), 'screenshot-gate');
  fs.mkdirSync(folder, { recursive: true });
  return path.join(folder, `${String(sessionId).replace(/[^\w-]/g, '_')}.json`);
}

function recordStart(input, file) {
  const root = tryGit(input.cwd, 'rev-parse', '--show-toplevel').trim();
  if (!root) return;
  const head = tryGit(root, 'rev-parse', '--verify', '-q', 'HEAD').trim();
  fs.writeFileSync(file, JSON.stringify({ root, cwd: input.cwd, head, files: uncommittedScreens(root) }));
}

function reason(start, changes, missing) {
  const files = changes.map(([file]) => file);
  const shown = files.slice(0, 8).join(', ') + (files.length > 8 ? `, and ${files.length - 8} more` : '');
  const sizes = missing.map(label => `${label} (${SIZES[label].join(' x ')})`).join(' and ');
  return `Screen files changed in this session (${shown}), and there is no ${sizes} screenshot newer than the last change. `
    + `Render each changed screen, save full-page PNG or JPEG screenshots in ${path.join(start.root, '.design-check')}, look at them, `
    + 'fix what is wrong, and name them in the report. If that folder is new, put a .gitignore containing * in it. '
    + 'If the screens cannot be rendered, or the change is not visible, or you are only pausing for an answer, '
    + 'say plainly that the screenshot check was not done and why, then finish. This check does not repeat for the same changes.';
}

function main() {
  const input = JSON.parse(fs.readFileSync(0, 'utf8'));
  const file = stateFile(input.session_id);
  if (!fs.existsSync(file)) {
    recordStart(input, file);
    return;
  }
  if (input.hook_event_name !== 'Stop') return; // resumed or compacted: keep the first record

  const start = JSON.parse(fs.readFileSync(file, 'utf8'));
  const changes = changedScreens(start);
  if (!changes.length) return;
  const missing = missingSizes(start, changes);
  if (!missing.length) return;

  const key = createHash('sha256').update(JSON.stringify(changes)).digest('hex');
  if (input.stop_hook_active || start.asked === key) {
    if (start.warned !== key) {
      fs.writeFileSync(file, JSON.stringify({ ...start, asked: key, warned: key }));
      console.log(JSON.stringify({ systemMessage: `Screens changed, but there is no new ${missing.join(' or ')} screenshot.` }));
    }
    return;
  }
  fs.writeFileSync(file, JSON.stringify({ ...start, asked: key }));
  console.log(JSON.stringify({ decision: 'block', reason: reason(start, changes, missing) }));
}

try {
  main();
} catch (error) {
  // A broken check must not trap the session.
  console.error(`Screenshot check skipped: ${error.message}`);
  process.exitCode = 1;
}
