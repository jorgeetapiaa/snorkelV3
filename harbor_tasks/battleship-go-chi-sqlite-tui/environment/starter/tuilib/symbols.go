package tuilib

func SymbolForResult(result string) string {
	switch result {
	case "hit":
		return HitSymbol
	case "sink":
		return SinkSymbol
	case "miss":
		return MissSymbol
	default:
		return WaterSymbol
	}
}
