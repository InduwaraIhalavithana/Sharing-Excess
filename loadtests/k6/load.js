// Sharing Excess load test (k6). Two scenarios at once, against the production build behind nginx:
//   browse: 200 people reading the site for 60 s (home, find food, a listing, events)
//   race:   50 signed-in recipients asking for the same 10 portions at the same moment
// Targets (plan §12): find-food p95 < 300 ms; under 1% failed requests; nothing oversold (checked afterwards by
// `manage.py loadtest --check`). Run with loadtests/run.ps1, which builds and removes a throwaway copy of the stack.
import http from "k6/http";
import { check, sleep } from "k6";
import { Counter } from "k6/metrics";

const BASE = __ENV.BASE || "https://proxy";
const data = JSON.parse(open("/data/loadtest.json"));
const held = new Counter("race_held");
const refused = new Counter("race_refused");

export const options = {
  insecureSkipTLSVerify: true, // the throwaway stack uses a self-signed certificate
  scenarios: {
    // People arrive over 10 s (all 200 in the same millisecond is not how visitors come), then stay for a minute.
    browse: {
      executor: "ramping-vus", startVUs: 0, exec: "browse",
      stages: [{ duration: "10s", target: 200 }, { duration: "60s", target: 200 }],
    },
    race: { executor: "per-vu-iterations", vus: data.sessions.length, iterations: 1, startTime: "30s", exec: "race" },
  },
  thresholds: {
    "http_req_duration{page:find_food}": ["p(95)<300"],
    "http_req_duration{page:listing}": ["p(95)<300"],
    "http_req_duration{page:home}": ["p(95)<400"],
    "http_req_duration{page:listing_signed_in}": ["p(95)<800"],
    http_req_failed: ["rate<0.01"],
    race_held: [`count<=${data.portions}`],
  },
};

const pages = [
  ["home", "/en/"],
  ["find_food", "/en/food/"],
  ["find_food", "/en/food/?district=kandy"],
  ["listing", `/en/food/${data.listing}/`],
  ["events", "/en/events/"],
];

export function browse() {
  const [name, path] = pages[Math.floor(Math.random() * pages.length)];
  const res = http.get(BASE + path, { tags: { page: name } });
  check(res, { "page loads": (r) => r.status === 200 });
  sleep(1 + Math.random() * 2);
}

export function race() {
  const session = data.sessions[__VU - 1] || data.sessions[(__VU - 1) % data.sessions.length];
  const jar = http.cookieJar();
  jar.set(BASE, "sessionid", session, { secure: true });
  const url = `${BASE}/en/food/${data.listing}/`;
  const page = http.get(url, { tags: { page: "listing_signed_in" } });
  const token = (page.body.match(/"X-CSRFToken": "([^"]+)"/) || [])[1];
  const res = http.post(`${url}request/`, { quantity: "1" }, {
    headers: { "X-CSRFToken": token, Referer: url },
    redirects: 0,
    tags: { page: "request" },
  });
  check(res, { "request answered": (r) => r.status === 302 });
  // The listing page then says whether the portion is held for this person.
  const after = http.get(url, { tags: { page: "listing_signed_in" } });
  if (after.body.includes("The donor has been told")) held.add(1); else refused.add(1);
}
