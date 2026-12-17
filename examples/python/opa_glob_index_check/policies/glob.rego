package poc

deny contains "executables are not allowed" if glob.match("*.exe", [], input.filename)
