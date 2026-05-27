package probe

func LayerFold(flags []bool) bool {
	ok := true
	for _, f := range flags {
		ok = ok && f
	}
	return ok
}
