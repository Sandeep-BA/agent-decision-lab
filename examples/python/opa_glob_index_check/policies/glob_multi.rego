package poc

deny contains "scripts under bin are not allowed" if glob.match("bin.*.sh", [], input.path)
deny contains "configs are not allowed" if glob.match("etc:*:conf", [":"], input.path)
