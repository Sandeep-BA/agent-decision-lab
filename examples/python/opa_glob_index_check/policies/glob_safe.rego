package poc

deny contains "executables are not allowed" if {
	m := glob.match("*.exe", [], input.filename)
	m
}
deny contains "backslashes are not allowed" if contains(input.filename, "\\")
