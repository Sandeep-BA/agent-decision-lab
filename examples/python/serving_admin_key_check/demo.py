"""Print the decision table and configuration findings. Author: Sandeep Belgavi."""
import json, secrets
from authtable import DESCRIBES, LEVELS, check_config, decide

API, ADMIN = secrets.token_hex(8), secrets.token_hex(8)  # generated per run; never printed
CONFIGS = {"none": (None, None), "api_key_only": (API, None), "admin_key_only": (None, ADMIN), "both": (API, ADMIN)}


def summary(api, admin):
    cell = {}
    for lvl in LEVELS:
        if decide(lvl, api, admin, None) == 200:
            cell[lvl] = "open"
        elif decide(lvl, api, admin, admin) == 403:
            cell[lvl] = "403 always"
        else:
            cell[lvl] = "admin key" if admin and decide(lvl, api, admin, admin) == 200 and decide(lvl, api, admin, api) != 200 else "api key"
    return cell


RESULTS = {"describes": DESCRIBES,
           "table": {name: summary(*keys) for name, keys in CONFIGS.items()},
           "findings": {name: check_config(bool(k[0]), bool(k[1])) for name, k in CONFIGS.items()}}

if __name__ == "__main__":
    print(json.dumps(RESULTS, indent=2))
