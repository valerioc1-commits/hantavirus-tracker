"""Check official endpoints; stage candidate data separately, never publish automatically."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen
try:
    from .build import SOURCE, group_cdc, read_who
except ImportError:
    from build import SOURCE, group_cdc, read_who

def read_url(url):
    request = Request(url, headers={"User-Agent":"HantavirusPortfolioDataCheck/2.0"})
    with urlopen(request, timeout=30) as response:
        return response.read()

def check(output, fetch=read_url):
    output.mkdir(parents=True, exist_ok=True)
    meta=json.loads((SOURCE/"metadata.json").read_text(encoding="utf-8"))
    snapshot=json.loads((SOURCE/"cdc_annual_public.json").read_bytes())
    report={"checked_utc":datetime.now(timezone.utc).isoformat(),
            "policy":"Never promote unreviewed candidates", "sources":[]}
    source=meta["cdc"]["endpoint"]
    try:
        raw=fetch(source)
        candidate=json.loads(raw)
        grouped=group_cdc(candidate)
        # A source schema change raises an error; an aggregate change requires review.
        changed=grouped!=group_cdc(snapshot)
        (output/"cdc_candidate.json").write_bytes(raw)
        report["sources"].append({"source":source,"status":"review required" if changed else "unchanged",
            "candidate_rows":len(candidate["Data"]),"candidate_cases":sum(r[-1] for r in grouped),
            "sha256":hashlib.sha256(raw).hexdigest()})
    except Exception as exc:
        report["sources"].append({"source":source,"status":"failed","error":str(exc)})
    for row in read_who(SOURCE/"who_outbreak_reports.csv"):
        source=row["source_url"]
        try:
            body=fetch(source)
            # Accessibility check only; we do not automatically extract or endorse updated counts.
            if b"hantavirus" not in body.lower():
                raise ValueError("Expected subject not found in source response")
            report["sources"].append({"source":source,"status":"reachable; content still requires human review"})
        except Exception as exc:
            report["sources"].append({"source":source,"status":"failed","error":str(exc)})
    (output/"source_check.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    return report

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("data/candidates"))
    args=parser.parse_args()
    report=check(args.output)
    print(json.dumps(report,indent=2))
    if any(r["status"] in {"failed","review required"} for r in report["sources"]):
        raise SystemExit(1)
