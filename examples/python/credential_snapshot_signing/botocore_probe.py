"""Torn reads of RefreshableCredentials during SigV4 signing, offline. Author: Sandeep Belgavi.
No AWS call is made. Synthetic credentials renew on every read when their lifetime is short."""
import datetime as dt
import importlib.metadata as md
import re

from botocore.auth import SigV4Auth
from botocore.awsrequest import AWSRequest
from botocore.credentials import RefreshableCredentials


def run(lifetime_minutes, frozen):
    n = {"renewals": 0}

    def renew():
        n["renewals"] += 1
        k = n["renewals"]
        return {"access_key": f"example-access-key-{k}", "secret_key": f"example-secret-key-{k}",
                "token": f"example-session-token-{k}",
                "expiry_time": (dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=lifetime_minutes)).isoformat()}

    creds = RefreshableCredentials.create_from_metadata(renew(), renew, "synthetic")
    before = n["renewals"]
    req = AWSRequest(method="POST", url="https://bedrock-runtime.us-east-1.amazonaws.com/model/x/invoke", data=b"{}")
    SigV4Auth(creds.get_frozen_credentials() if frozen else creds, "bedrock", "us-east-1").add_auth(req)
    key = re.search(r"Credential=example-access-key-(\d+)/", req.headers["Authorization"])[1]
    tok = re.search(r"token-(\d+)", req.headers["X-Amz-Security-Token"])[1]
    return {"lifetime_min": lifetime_minutes, "frozen": frozen, "renewals_during_signing": n["renewals"] - before,
            "access_key_from_renewal": int(key), "token_from_renewal": int(tok), "consistent": key == tok}


if __name__ == "__main__":
    print("botocore", md.version("botocore"))
    for life in (60, 14, 9):
        for frozen in (False, True):
            print(run(life, frozen))
