# Rewrite without a contains rule at the same reference. Author: Sandeep Belgavi.
package orders

base_granted[u] := {"viewer"} & {"editor"} if some u in data.users

extra_granted[u] contains "admin" if {
	u := "alice"
	input.breakglass
}

roles[u].granted := base_granted[u] | object.get(extra_granted, u, set()) if some u in data.users
