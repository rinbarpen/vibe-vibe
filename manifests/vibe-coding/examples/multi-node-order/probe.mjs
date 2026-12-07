import { request } from './state.mjs';

// Promise.all opens concurrent HTTP requests from inside the probe's container.
const jobs = JSON.parse(process.argv[2]);
const results = await Promise.all(jobs.map(async ([method, url]) => {
  const result = await request(url, method, 6000);
  return { url, ...result };
}));
console.log(JSON.stringify(results));
