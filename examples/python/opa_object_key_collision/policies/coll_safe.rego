package poc

requested := {concat("/", [r.resource, r.action]): true | some r in input.requests}

deny contains "deleting the db is not allowed" if requested["db/delete"]
