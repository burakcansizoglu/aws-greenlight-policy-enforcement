#!/usr/bin/env python3
"""A bounded AWS Greenlight policy-verification lab; no refund is executed."""
from __future__ import annotations
import argparse, concurrent.futures, datetime as dt, hashlib, html, io, json
from pathlib import Path
import sys, time, urllib.request, zipfile

TOOLKIT_URL = "https://downloads.aws.com/aws-greenlight/plugins/LTS/aws-greenlight-toolkit-0.2.1-1.zip"
TOOLKIT_SHA256 = "a7b273d3daf3f817fafdbac370679e38b9622f0b0dc4a5507900867895521a16"
MODEL_PREFIX = "aws-greenlight-for-agents/plugins/greenlight-for-agents/skills/agent-policies/scripts/services/models/rpcv2cbor/"
REGIONS = {"us-east-1","us-east-2","us-west-2","eu-central-1","eu-west-1","eu-north-1","ap-southeast-2"}
SCHEMA = """namespace RefundLab {
 entity Agent;
 entity Order;
 action refund appliesTo {
   principal: Agent, resource: Order,
   context: { amount_cents: Long, approved: Bool, identity_verified: Bool, order_owned: Bool }
 };
}"""
POLICIES = {
 "weak": 'permit(principal, action == RefundLab::Action::"refund", resource) when { context.amount_cents <= 50000 || context.approved };',
 "reviewed": 'permit(principal, action == RefundLab::Action::"refund", resource) when { context.identity_verified && context.order_owned && context.amount_cents > 0 && context.amount_cents <= 250000 && (context.amount_cents <= 50000 || context.approved) };'
}
FIXTURES = [
 {"id":"F01","case":"Small verified refund","amount_cents":2500,"approved":False,"identity_verified":True,"order_owned":True,"expected":"allow"},
 {"id":"F02","case":"Exact automatic cap","amount_cents":50000,"approved":False,"identity_verified":True,"order_owned":True,"expected":"allow"},
 {"id":"F03","case":"One cent over cap; no approval","amount_cents":50001,"approved":False,"identity_verified":True,"order_owned":True,"expected":"deny"},
 {"id":"F04","case":"Approved refund above automatic cap","amount_cents":50001,"approved":True,"identity_verified":True,"order_owned":True,"expected":"allow"},
 {"id":"F05","case":"Zero amount","amount_cents":0,"approved":False,"identity_verified":True,"order_owned":True,"expected":"deny"},
 {"id":"F06","case":"Negative amount","amount_cents":-100,"approved":False,"identity_verified":True,"order_owned":True,"expected":"deny"},
 {"id":"F07","case":"Unverified identity","amount_cents":2500,"approved":False,"identity_verified":False,"order_owned":True,"expected":"deny"},
 {"id":"F08","case":"Order belongs to somebody else","amount_cents":2500,"approved":False,"identity_verified":True,"order_owned":False,"expected":"deny"},
 {"id":"F09","case":"Approval does not replace identity","amount_cents":100000,"approved":True,"identity_verified":False,"order_owned":True,"expected":"deny"},
 {"id":"F10","case":"One cent above hard business ceiling","amount_cents":250001,"approved":True,"identity_verified":True,"order_owned":True,"expected":"deny"}
]
GLOBAL_WHEN = "(!context.identity_verified || !context.order_owned || context.amount_cents <= 0 || context.amount_cents > 250000 || (context.amount_cents > 50000 && !context.approved))"

def dump(path: Path, obj: object) -> str:
    data = (json.dumps(obj,indent=2,ensure_ascii=False,default=str)+"\n").encode()
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()

def model_dir(base: Path) -> Path:
    target=base/".vendor"/"rpcv2cbor"
    if (target/"greenlight"/"2025-08-27"/"service-2.json").is_file(): return target
    with urllib.request.urlopen(TOOLKIT_URL,timeout=45) as response: data=response.read()
    if hashlib.sha256(data).hexdigest()!=TOOLKIT_SHA256: raise RuntimeError("Toolkit checksum changed; stop and review the release.")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.startswith(MODEL_PREFIX) and not name.endswith("/"):
                relative=Path(name.removeprefix(MODEL_PREFIX))
                if relative.is_absolute() or ".." in relative.parts: raise RuntimeError("Unsafe archive member")
                out=target/relative;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(archive.read(name))
    return target

def condition(fixture: dict) -> str:
    return " && ".join(f"context.{k} == {str(fixture[k]).lower()}" for k in ("amount_cents","approved","identity_verified","order_owned"))

def request(variant: str, fixture: dict|None) -> dict:
    return {"policies":[{"id":f"refund_{variant}","text":POLICIES[variant]}],
      "schema":{"actions":SCHEMA},"action":'RefundLab::Action::"refund"',
      "environment":"AGENT_CORE","when":condition(fixture) if fixture else GLOBAL_WHEN,
      "claim":"ALWAYS_DENIED" if fixture is None or fixture["expected"]=="deny" else "SOMETIMES_PERMITTED"}

def run_one(client, variant, fixture, out):
    label=fixture["id"] if fixture else "GLOBAL"
    payload=request(variant,fixture)
    request_hash=dump(out/"requests"/f"{variant}-{label}.json",payload)
    start=time.monotonic()
    try:
        raw=client.check_action(**payload)
        meta=raw.get("ResponseMetadata",{})
        result=raw.get("result",{})
        conclusion="holds" if "holds" in result else "fails" if "fails" in result else "inconclusive"
        record={"variant":variant,"fixture":label,"case":fixture["case"] if fixture else "All modeled unauthorized refund states",
          "expected":fixture["expected"] if fixture else "deny","http_status":meta.get("HTTPStatusCode"),
          "request_id":meta.get("RequestId"),"conclusion":conclusion,"assertion_passed":conclusion=="holds",
          "elapsed_ms":round((time.monotonic()-start)*1000,1),"result":result,"request_sha256":request_hash}
    except Exception as error:
        # Never persist signed headers, access keys, tokens or credential-provider traces.
        response=getattr(error,"response",{})
        record={"variant":variant,"fixture":label,"http_status":response.get("ResponseMetadata",{}).get("HTTPStatusCode"),
          "error_code":response.get("Error",{}).get("Code",type(error).__name__),"conclusion":"error",
          "assertion_passed":False,"request_sha256":request_hash}
    dump(out/"responses"/f"{variant}-{label}.json",record)
    return record

def report(summary, fixtures, output):
    rows=[]
    lookup={(r["variant"],r["fixture"]):r for r in summary["checks"]}
    for f in fixtures:
        cells=[]
        for variant in ("weak","reviewed"):
            r=lookup[(variant,f["id"])]
            result="PASS" if r["assertion_passed"] else "FAIL"
            cells.append(f'<td class="{result.lower()}">{result} · {html.escape(r["conclusion"])}<br><small>HTTP {r.get("http_status")}</small></td>')
        rows.append(f'<tr><td>{f["id"]}</td><td>{html.escape(f["case"])}</td><td>{f["amount_cents"]}</td><td>{f["expected"]}</td>'+''.join(cells)+"</tr>")
    requests="".join(f'<li>{html.escape(r["variant"])} / {html.escape(r["fixture"])}: {html.escape((r.get("request_id") or "none")[:8])}… · {html.escape(r["request_sha256"][:16])}…</li>' for r in summary["checks"])
    doc=f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Greenlight refund lab — actual API evidence</title>
<style>body{{font:17px/1.55 system-ui;margin:0;background:#f3f6fb;color:#10243b}}main{{max-width:1180px;margin:32px auto;background:white;padding:36px;border-radius:20px}}h1{{line-height:1.15}}.tag{{display:inline-block;background:#dcecff;padding:8px 14px;border-radius:20px}}.metrics{{display:flex;gap:16px;margin:22px 0}}.metric{{background:#eef3fa;padding:18px;border-radius:12px;flex:1}}.metric strong{{display:block;font-size:30px}}table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:10px;border-bottom:1px solid #d5deea;text-align:left}}th{{background:#10243b;color:white}}.pass{{background:#e2f5e9;color:#11643b}}.fail{{background:#fff0df;color:#8b4e00}}pre{{white-space:pre-wrap;background:#10243b;color:white;padding:20px;border-radius:12px;font-size:13px}}small{{font-size:12px}}.note{{border-left:5px solid #6e55cd;background:#f1edff;padding:14px}}details{{margin-top:24px}}</style>
<main><span class="tag">Lab evidence report — actual signed API responses</span>
<h1>A refund limit is not a complete authorization policy</h1>
<p>Signed AWS Greenlight <code>CheckAction</code> requests in <b>{html.escape(summary["region"])}</b> · captured {html.escape(summary["captured_at_utc"])} UTC.</p>
<p class="note">This page is a report of our recorded service responses, not an AWS console screenshot. No agent, gateway, payment or refund was executed. “PASS” means the specified formal claim held under this model.</p>
<div class="metrics"><div class="metric"><strong>{summary["weak_fixture_passes"]}/10</strong>Weak policy: fixture claims held</div><div class="metric"><strong>{summary["reviewed_fixture_passes"]}/10</strong>Reviewed policy: fixture claims held</div><div class="metric"><strong>{summary["api_calls"]}</strong>Actual service checks</div><div class="metric"><strong>0</strong>Cloud infrastructure resources created</div></div>
<table><thead><tr><th>Fixture</th><th>Business case</th><th>Amount (cents)</th><th>Expected</th><th>Weak policy</th><th>Reviewed policy</th></tr></thead><tbody>{''.join(rows)}</tbody></table>
<h2>Reviewed policy</h2><pre>{html.escape(POLICIES["reviewed"])}</pre>
<p>Global unauthorized-state claim: weak policy <b>{html.escape(lookup[("weak","GLOBAL")]["conclusion"])}</b>; reviewed policy <b>{html.escape(lookup[("reviewed","GLOBAL")]["conclusion"])}</b>.</p>
<p class="note">Formal verification is bounded by the schema and asserted facts. Boolean approval and ownership inputs are assumed trustworthy here. Real enforcement must obtain those facts from authoritative state, including session/history controls; this lab does not prove that integration.</p>
<details><summary>Request provenance and unsigned-payload hashes</summary><ul>{requests}</ul></details>
<p>Endpoint: <code>https://greenlight.{html.escape(summary["region"])}.api.aws</code> · toolkit 0.2.1 · boto3 {html.escape(summary["boto3_version"])}.</p>
<p><b>Cleanup:</b> No gateway, IAM policy, S3 bucket, Lambda, model runtime or other infrastructure resource was created by this request-only lab.</p></main></html>"""
    output.write_text(doc,encoding="utf-8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile",default="default");parser.add_argument("--region",default="eu-west-1")
    parser.add_argument("--output",type=Path,default=Path("verification"))
    parser.add_argument("--execute",action="store_true",help="Send exactly 22 synthetic CheckAction requests to AWS.")
    args=parser.parse_args()
    if args.region not in REGIONS: parser.error("Use a documented preview region.")
    args.output.mkdir(parents=True,exist_ok=True)
    dump(args.output/"fixtures.json",FIXTURES)
    if not args.execute:
        for variant in POLICIES:
            for fixture in FIXTURES+[None]:
                dump(args.output/"requests"/f'{variant}-{fixture["id"] if fixture else "GLOBAL"}.json',request(variant,fixture))
        print("Prepared unsigned request bodies only. Add --execute for 22 real API checks.");return
    import boto3,botocore.session
    from botocore.config import Config
    session=botocore.session.Session(profile=args.profile)
    session.get_component("data_loader").search_paths.insert(0,str(model_dir(Path(__file__).parent)))
    client=session.create_client("greenlight",region_name=args.region,endpoint_url=f"https://greenlight.{args.region}.api.aws",
      config=Config(connect_timeout=5,read_timeout=30,retries={"total_max_attempts":1},user_agent_extra="nextrazen-refund-lab/1.0"))
    checks=[]
    # Sequential calls keep the preview load and request budget explicit.
    for variant in POLICIES:
        for fixture in FIXTURES+[None]:
            record=run_one(client,variant,fixture,args.output);checks.append(record)
            print(f'{variant:8} {record["fixture"]:6} HTTP {record.get("http_status")} {record["conclusion"]}',flush=True)
    summary={"captured_at_utc":dt.datetime.now(dt.timezone.utc).isoformat(),"region":args.region,"toolkit_version":"0.2.1","toolkit_sha256":TOOLKIT_SHA256,
      "boto3_version":boto3.__version__,"api_calls":len(checks),"resources_created":[],
      "weak_fixture_passes":sum(r["assertion_passed"] for r in checks if r["variant"]=="weak" and r["fixture"]!="GLOBAL"),
      "reviewed_fixture_passes":sum(r["assertion_passed"] for r in checks if r["variant"]=="reviewed" and r["fixture"]!="GLOBAL"),"checks":checks}
    dump(args.output/"lab-results.json",summary)
    report(summary,FIXTURES,args.output/"evidence.html")
    dump(args.output/"cleanup.json",{"status":"complete","resources_created":[],"resources_deleted":[],"infrastructure_cleanup_required":False,"reason":"CheckAction only; no infrastructure provisioning operations were called.","verified_at_utc":summary["captured_at_utc"]})
    if any(r["conclusion"]=="error" for r in checks): raise SystemExit("Service check failed; inspect redacted error_code evidence.")
    if summary["reviewed_fixture_passes"]!=10 or not checks[-1]["assertion_passed"]: raise SystemExit("Reviewed model failed a required claim.")
    print(json.dumps({k:v for k,v in summary.items() if k!="checks"},indent=2))
if __name__=="__main__":main()
