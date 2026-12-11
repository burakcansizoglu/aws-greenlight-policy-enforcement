# Greenlight refund-policy verification lab

This lab sends actual signed AWS Greenlight CheckAction requests. It does not execute refunds, deploy a gateway or create cloud infrastructure.

## Tested environment

- WSL Ubuntu; Python 3.11
- AWS CLI 2.43.7 (authentication check)
- boto3/botocore 1.44.23
- Official AWS Greenlight toolkit 0.2.1, package revision 1
- Region eu-west-1
- Captured suite: 22 HTTP 200 service responses; weak policy 4/10 fixture claims hold, reviewed policy 10/10; aggregate unauthorized-state property fails/holds respectively.

## Prerequisites

Use your own authorized sandbox profile and a documented preview region. The identity needs Greenlight CheckAction permission and any required preview eligibility. This lab does not attach or expand IAM permissions. AWS usage may be billable; keep the explicit request count in mind.

The official toolkit's service model is downloaded from its versioned AWS URL, verified by SHA-256 and cached under .vendor/. It is not included in this repository. Review AWS's toolkit license and preview terms before use.

## Prepare and execute

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
# Offline preparation only:
.venv/bin/python lab.py --output verification
# Exactly 22 actual service checks:
.venv/bin/python lab.py --profile YOUR_SANDBOX_PROFILE --region eu-west-1 --execute --output verification
```

Open verification/evidence.html in a browser. It is a lab report, not an AWS console. Each response records its request ID and unsigned-body hash. No signed authorization headers or credentials are persisted.

## Interpret the results correctly

The global property quantifies over the supplied schema, not the real world. Approval, identity and ownership booleans are assumed true facts in this introductory model; a production integration must source them from authoritative state. No runtime enforcement, agent behavior, payment execution, performance benchmark or production readiness is established by this lab.

## Cleanup

No cloud infrastructure is provisioned. The runner writes verification/cleanup.json with its empty resource ledger. Remove only this checkout's disposable runtime/cache:

```bash
python3 cleanup_local.py
```

Keep evidence, code and article assets. Do not copy AWS credential directories, tokens, Terraform state or private account data into the repository.

## Layout

- lab.py: bounded runner and evidence report renderer
- requirements.txt: exact tested Python dependency versions
- cleanup_local.py: boundary-checked removal of this checkout's .venv and .vendor only
- .gitignore: excludes disposable dependencies, credentials and generated local evidence

Terraform is intentionally unnecessary for a request-only verification lab. A gateway-enforcement follow-up needs a separately owned deployment and teardown plan.

## References

- https://docs.aws.amazon.com/greenlight/latest/userguide/what-is-greenlight.html
- https://docs.aws.amazon.com/greenlight/latest/userguide/setting-up.html
- https://docs.aws.amazon.com/greenlight/latest/userguide/limitations.html
- https://docs.aws.amazon.com/greenlight/latest/userguide/clean-up.html
