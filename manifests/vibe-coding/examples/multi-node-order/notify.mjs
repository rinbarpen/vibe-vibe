import { readState, request, writeState } from './state.mjs';

const path = '/state/deliveries.json';
const deliveries = readState(path, []);
const skipAck = process.argv.includes('--skip-ack');
const queue = await request('http://orders:8080/outbox');
if (queue.status !== 200 || !Array.isArray(queue.body)) throw new Error('outbox unavailable');
let written = 0;
let duplicates = 0;
let acked = 0;
for (const id of queue.body) {
  if (deliveries.includes(id)) {
    duplicates += 1;
  } else {
    deliveries.push(id);
    writeState(path, deliveries); // The side effect is a local receipt, not an email.
    written += 1;
  }
  if (skipAck) {
    console.log(JSON.stringify({ written, duplicates, acked }));
    process.exit(75); // Controlled failure: receipt persisted but event still pending.
  }
  const result = await request(`http://orders:8080/ack/${id}`, 'POST');
  if (result.status !== 200) throw new Error(`ack failed: ${result.status}`);
  acked += 1;
}
console.log(JSON.stringify({ written, duplicates, acked }));
