package refunds

# Unrelated policy: privileged only if the caller holds an admin role.
privileged := {r | some r in input.roles} & {"admin"}

default allow := false

allow if count(privileged) > 0
