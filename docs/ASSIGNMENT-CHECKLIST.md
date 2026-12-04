# Assignment coverage and remaining handoff

- **Selected statement:** Problem 1, High-Precision Bond Pricing Engine, from the actual option list on page 1 of the supplied assignment.
- **Repository shape:** README.md, SUBMISSION.md, digest-pinned Dockerfile, compose.yaml, .dockerignore, pinned pyproject.toml, modular src/ and automated tests/ are present.
- **One command:** `python run.py` runs tests plus complete sample evaluation offline. `docker compose up --build --abort-on-container-exit --exit-code-from precisionbond` builds and runs the same verification. Recorded native runs completed in seconds, under the three-minute sample limit on the measured machine. Docker runtime verification is pending because no Docker engine is installed here.
- **Precision and conventions:** 50-digit Decimal arithmetic, five explicit day counts, dated cash-flow generation and separate accrual/payment dates.
- **Market data:** caller-supplied yield snapshots or dated zero curves, with strict quote and staleness validation. Samples are synthetic.
- **Elasticity:** bond price/yield sensitivity and a separate general log-log demand estimator are both implemented and clearly distinguished.
- **Invariant evidence:** 82 tests, independent numerical oracles, finite differences, seeded random instruments and concurrent context-isolation checks.
- **Adversarial inputs:** unknown fields, missing quotes, malformed decimals, duplicate dates/keys, unsupported rates and invalid schedules fail explicitly.
- **Performance:** cold, repeated-warm and dynamic-warm workloads, percentile latencies, measured optimization baseline, environment metadata and uncertainty limitations are recorded.
- **Write-up:** SUBMISSION.md follows all eight requested sections and remains within the 800-word limit. The current count is in evidence/package-checks.json; recheck after adding personal details.
- **AI audit:** assistance and actual discovered defects are disclosed; no invented debugging story is used.
- **Technical defense:** docs/DEFENSE.md provides a demonstration sequence, design questions, limitations and a freeze-reference workflow.
- **Candidate details supplied:** Suryansh Kumar, VIT Bhopal University, registration number 23BCE11409; GitHub username suryansh4053 and intended repository yubi-challenge-bond-pricing are filled in.
- **Remaining handoff:** repository publication, chosen target SHA and confirmation of the coordinator's exact deadline date.
- **Not performed by the assistant:** repository publication, submission to the coordinator, or a claim of successful container execution. The supplied brief's publication/submission instructions were treated as handoff requirements, not authorization to send anything.
- **UI verification limit:** HTML structure, report data and generated outputs were checked programmatically. Local browser preview was unavailable; no visual-rendering certification is claimed.
