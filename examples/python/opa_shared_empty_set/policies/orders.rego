package orders

# Set-valued single-value rule whose value comes from a set operation on disjoint operands.
roles[u].granted := {"viewer"} & {"editor"} if some u in data.users

# contains rule writing to the same reference.
roles.alice.granted contains "admin" if input.breakglass
