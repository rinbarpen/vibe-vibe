import { createServer } from 'node:http';
import { readState, writeState, request } from './state.mjs';

const path = '/state/orders.json';
let state = readState(path, { orders: [], acked: [] });
const route = /^\/(orders|ack)\/([A-Za-z0-9-]{1,64})$/;
const reply = (res, status, body) => {
  res.writeHead(status, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(body));
};
function commit(next) {
  writeState(path, next);
  state = next;
}

createServer(async (req, res) => {
  try {
    if (req.method === 'GET' && req.url === '/health') return reply(res, 200, { service: 'orders' });
    if (req.method === 'GET' && req.url === '/outbox') {
      return reply(res, 200, state.orders.filter(id => !state.acked.includes(id)));
    }
    const [, action, id] = route.exec(req.url) ?? [];
    if (req.method !== 'POST' || !id) return reply(res, 404, { error: 'not-found' });
    if (action === 'ack') {
      if (!state.orders.includes(id)) return reply(res, 404, { error: 'unknown-event' });
      if (!state.acked.includes(id)) commit({ ...state, acked: [...state.acked, id] });
      return reply(res, 200, { event_id: id });
    }
    if (state.orders.includes(id)) return reply(res, 200, { order_id: id });

    let reservation;
    try {
      reservation = await request(`http://stock:8080/reserve/${id}`, 'POST');
    } catch {
      return reply(res, 503, { error: 'inventory-unavailable', retry_with_same_id: true });
    }
    if (reservation.status === 409) return reply(res, 409, { error: 'sold-out' });
    if (reservation.status !== 200 || reservation.body.reservation_id !== id) {
      return reply(res, 503, { error: 'reservation-not-confirmed', retry_with_same_id: true });
    }
    // Concurrent replies resume one at a time in this single Node.js writer.
    if (state.orders.includes(id)) return reply(res, 200, { order_id: id });
    commit({ ...state, orders: [...state.orders, id] }); // The order also represents its outbox event.
    return reply(res, 201, { order_id: id });
  } catch (error) {
    console.error(error);
    return reply(res, 500, { error: 'order-write-failed' });
  }
}).listen(8080, '0.0.0.0');
