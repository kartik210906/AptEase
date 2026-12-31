import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const projectRoot = fileURLToPath(new URL('../', import.meta.url));
const viteCli = fileURLToPath(new URL('../node_modules/vite/bin/vite.js', import.meta.url));
const python = process.env.APTEASE_PYTHON || (process.platform === 'win32' ? 'python' : 'python3');

const api = spawn(python, ['-m', 'uvicorn', 'backend.main:app', '--host', '0.0.0.0', '--port', '8000'], {
  cwd: projectRoot,
  stdio: 'inherit',
});
const web = spawn(process.execPath, [viteCli, '--host', '0.0.0.0', '--port', '5173', '--strictPort'], {
  cwd: projectRoot,
  stdio: 'inherit',
});

let stopping = false;
function stop(code = 0) {
  if (stopping) return;
  stopping = true;
  for (const child of [api, web]) {
    if (child.exitCode === null && child.signalCode === null) child.kill();
  }
  process.exitCode = code;
}

api.once('error', error => console.error(`Could not start AptEase API: ${error.message}`));
api.once('exit', (code, signal) => {
  if (!stopping) console.log(`AptEase API ${signal ? `stopped (${signal})` : `exited (${code ?? 0})`}; Vite remains available.`);
});
web.once('error', error => {
  console.error(`Could not start Vite: ${error.message}`);
  stop(1);
});
web.once('exit', (code, signal) => {
  if (!stopping) {
    if (signal) console.log(`Vite stopped (${signal}).`);
    stop(code ?? 1);
  }
});

process.once('SIGINT', () => stop(0));
process.once('SIGTERM', () => stop(0));
