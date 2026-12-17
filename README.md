# AWS Greenlight: verify the refund policy before granting authority

A support agent needs permission to refund an order. A rule saying “above $500 needs approval” leaves identity, ownership, zero or negative amounts, and maximum authority unanswered. This lab makes those gaps visible through the real AWS Greenlight verification service.

[Nextrazen walkthrough · What AWS Greenlight enforces and what your team must decide](https://www.nextrazen.com/blog/what-aws-greenlight-enforces-and-what-your-team-must-decide)

## Architecture

![Local Python client, offline input preparation, AWS Greenlight verification API and returned results](drawings/architecture-animated.webp)

[Static diagram](drawings/architecture-static.png) · [Animated SVG](drawings/architecture-animated.svg)

- **Local:** a Python command-line script, synthetic fixtures, policies and the AWS SDK. Without `--execute`, it generates unsigned request JSON offline.
- **AWS:** the managed Greenlight `CheckAction` API checks the submitted policy model. Actual verification needs network access and an authorized AWS profile.
- **Result:** JSON responses and an HTML report. Runtime enforcement in a gateway or Strands Box is a separate integration; no refund is executed here.

## Recorded inputs, outputs and verification messages

[Open the complete 11 December 2026 run](evidence/2026-12-11/README.md).

The folder contains all **22 unsigned request bodies**, their observed service outputs, the ten fixtures and readable assertion messages. Request hashes match the recorded run.

| Check | Weak policy | Reviewed policy |
|---|---:|---:|
| Fixture expectations that held | 4 / 10 | 10 / 10 |
| Aggregate unauthorized-state claim | Fails | Holds |
| Measured service checks | 11 | 11 |
| Refunds executed | 0 | 0 |

The claims apply to the supplied schema and trusted facts. This experiment does not test natural-language policy generation, temporal/session rules or a deployed agent integration.

## Run the lab

```bash
cd code
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt

# Prepare the 22 unsigned inputs without an AWS call:
.venv/bin/python lab.py --output verification

# Verify against AWS using your authorized sandbox profile:
.venv/bin/python lab.py \
  --profile YOUR_SANDBOX_PROFILE \
  --region eu-west-1 \
  --execute \
  --output verification

# Remove the lab-owned local environment and toolkit cache:
python3 cleanup_local.py
```

[Full instructions and prerequisites](code/README.md)

The runner pins the official toolkit service-model download by version and SHA-256. It creates no gateway, IAM policy, Lambda, storage bucket, dashboard or model runtime. Request count is bounded; billed Greenlight cost was not measured, and the absence of created resources is not a $0 cost claim.

Original lab automation and synthetic inputs: MIT, copyright 2026 Burak Cansizoglu. AWS service/toolkit material retains its upstream terms and is fetched from the official source at runtime. [AWS Greenlight documentation](https://docs.aws.amazon.com/greenlight/latest/userguide/what-is-greenlight.html).
