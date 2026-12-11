# AWS Greenlight policy-verification lab

A small reproducible lab for a synthetic refund authorization problem. It compares a deliberately incomplete Cedar policy with reviewed identity, ownership and amount conditions through the actual Greenlight CheckAction API.

## Architecture

![Greenlight lab architecture: business contract, reviewed policy, Greenlight check and decision boundary](drawings/architecture-animated.webp)

[Static diagram](drawings/architecture-static.png) is available for reduced-motion viewing.

The diagram shows the verification flow and its limits. A formal policy claim does not prove a deployed gateway, agent or refund integration.
## Run

```bash
cd code
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
aws sts get-caller-identity
python lab.py --help
```

Follow code/README.md for the exact run arguments and cleanup command. Use a disposable authorized AWS profile and a supported Greenlight preview region. The runner downloads the pinned official service model and verifies its SHA256; the vendor archive is not distributed here.

The fixture suite makes 22 service requests: ten cases under each policy and two aggregate claims. It does not create a gateway, IAM policy, Lambda, storage bucket, model runtime or refund. Formal claims are bounded by the schema and asserted facts; this is not proof of deployed runtime enforcement or trustworthy identity provenance.

Use the cleanup script for the lab-owned local runtime and download cache. Keep credentials outside the checkout. Raw account evidence, API receipts, screenshots and article assets are retained separately in the author's archive and are not part of this source repository.

Original lab code is MIT licensed, copyright 2026 Burak Cansizoglu. AWS service/toolkit material retains its upstream terms and is fetched from the official source at runtime. See the pinned URLs in code/lab.py and the AWS Greenlight documentation: https://docs.aws.amazon.com/greenlight/latest/userguide/what-is-greenlight.html