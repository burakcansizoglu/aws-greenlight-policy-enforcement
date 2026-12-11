# Recorded Greenlight input, output and verification messages

These are the actual results of the synthetic refund-policy run captured on 2026-12-11T22:26:13.607961+00:00 in `eu-west-1`.

- `requests/`: the 22 unsigned JSON request bodies sent to `CheckAction`, byte-for-byte copies whose SHA-256 values match the summary.
- `responses/`: the corresponding observed HTTP status, formal result, example or counterexample, elapsed request time and assertion outcome. Transport request identifiers are omitted; the service result payload is unchanged.
- `verification-summary.json`: all checks together, tested toolkit/SDK versions and the pinned toolkit hash.
- `verification-messages.txt`: readable copies of all assertion messages.
- `fixtures.json`: the ten synthetic business cases.

Ten fixture checks and one aggregate unauthorized-state claim were evaluated for each of two policies: 22 measured API calls. Two preliminary setup probes are outside this measured suite. The weak policy met 4/10 fixture expectations; the reviewed policy met 10/10. The aggregate claim failed for the weak policy and held for the reviewed model.

`holds` and `fails` describe the asserted formal property, not an actual refund being approved or executed. For expected-deny fixtures the claim is `ALWAYS_DENIED`; for expected-allow fixtures it is `SOMETIMES_PERMITTED`. The aggregate check asks whether the action is always denied for the modeled unauthorized states.

No gateway, agent, payment integration or runtime refund was deployed. The boolean identity, ownership and approval inputs are trusted assumptions in this model. Request timings are individual observed calls, not a performance benchmark or production latency estimate.

Reproduce the run with the instructions in [the code README](../../code/README.md). Run without `--execute` to generate request bodies offline. `--execute` requires authorized AWS credentials, network access and supported Greenlight access.
