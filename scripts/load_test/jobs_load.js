import http from "k6/http";
import { check, sleep } from "k6";
import { Counter } from "k6/metrics";

// Run locally against Docker Compose:
//   k6 run scripts/load_test/jobs_load.js
// Or override target & rate-limit test:
//   BASE_URL=http://127.0.0.1:8000 k6 run scripts/load_test/jobs_load.js

const BASE_URL = __ENV.BASE_URL || "http://127.0.0.1:8000";
const rateLimitedCount = new Counter("http_429_rate_limited");

export const options = {
  stages: [
    { duration: "15s", target: 25 },  // Warm-up
    { duration: "30s", target: 60 },  // Sustained load
    { duration: "15s", target: 100 }, // Peak burst
    { duration: "10s", target: 0 },   // Ramp-down
  ],
  thresholds: {
    http_req_duration: ["p(95)<500"], // 95% of requests finish under 500ms
    http_req_failed: ["rate<0.05"],   // <5% unexpected failures (excluding 429 if expected)
  },
};

export default function () {
  const vuId = `vu-${__VU}`;
  const idemKey = `k6-${__VU}-${__ITER}-${Date.now()}`;

  const payload = JSON.stringify({
    document_text: "Load test document for FastAPI async queue and rate limiting.",
    task_type: "summarize",
    metadata: { simulate_delay_seconds: 0.05 },
  });

  // Give each VU its own X-Client-ID so per-client rate limiting is exercised realistically.
  const params = {
    headers: {
      "Content-Type": "application/json",
      "Idempotency-Key": idemKey,
      "X-Client-ID": vuId,
    },
    responseCallback: http.expectedStatuses(202, 429),
  };

  const res = http.post(`${BASE_URL}/jobs`, payload, params);

  if (res.status === 429) {
    rateLimitedCount.add(1);
  }

  check(res, {
    "status is 202 or 429": (r) => r.status === 202 || r.status === 429,
    "has X-Request-ID header": (r) => Boolean(r.headers["X-Request-Id"] || r.headers["X-Request-ID"]),
  });

  sleep(0.2);
}
