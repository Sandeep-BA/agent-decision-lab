"""Which descriptors hit the old bound. Author: Sandeep Belgavi."""
import json
from ae_model import connect, AE_READABLE

if __name__ == "__main__":
    old, _ = connect(4300)
    new, _ = connect(4300, fixed=True)
    bad, res = connect(1100, stray=AE_READABLE)
    print(json.dumps({"old_bound_out_of_bounds_fds": old.out_of_bounds, "old_final_nevents": old.nevents,
                      "fixed_bound_out_of_bounds_fds": new.out_of_bounds, "readable_stray_never_read_count": sum(v == "never_read" for v in res.values()),
                      "readable_stray_first_never_read": min(fd for fd, v in res.items() if v == "never_read")}, indent=1))
