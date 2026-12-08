import { readFileSync, writeFileSync, renameSync } from 'node:fs';

// Single writer per store. Rename keeps complete snapshots visible; this demo
// does not claim power-loss durability or multi-replica locking.
export function readState(path, empty) {
  try {
    return JSON.parse(readFileSync(path, 'utf8'));
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    return empty;
  }
}

export function writeState(path, state) {
  writeFileSync(path + '.next', JSON.stringify(state) + '\n');
  renameSync(path + '.next', path);
}

export async function request(url, method = 'GET', timeout = 2500) {
  const res = await fetch(url, { method, signal: AbortSignal.timeout(timeout) });
  return { status: res.status, body: await res.json() };
}
