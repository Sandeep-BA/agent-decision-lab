package poc

requested := {[r.resource, r.action]: true | some r in input.requests}

deny contains "deleting the db is not allowed" if requested[["db", "delete"]]
