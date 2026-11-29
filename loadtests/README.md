# Load tests and Lighthouse

- `run.ps1`: k6 load test on a throwaway copy of the stack (own database, removed afterwards). Results and targets are
  in [docs/quality.md](../docs/quality.md).
  ```powershell
  powershell -ExecutionPolicy Bypass -File loadtests\run.ps1
  ```
- `k6/load.js`: 200 people browsing plus 50 racing for 10 portions.
- `lighthouse/`: a Lighthouse image for local runs (CI uses `lighthouserc.json` on the GitHub runner).
