package tuilib

type Placement struct {
	Row         int    `json:"row"`
	Col         int    `json:"col"`
	Length      int    `json:"length"`
	Orientation string `json:"orientation"`
}

var FleetP1 = []Placement{
	{Row: 0, Col: 0, Length: 5, Orientation: "horizontal"},
	{Row: 2, Col: 0, Length: 4, Orientation: "horizontal"},
	{Row: 4, Col: 0, Length: 3, Orientation: "horizontal"},
	{Row: 6, Col: 0, Length: 3, Orientation: "horizontal"},
	{Row: 8, Col: 0, Length: 2, Orientation: "horizontal"},
}

var FleetP2 = []Placement{
	{Row: 0, Col: 6, Length: 5, Orientation: "vertical"},
	{Row: 1, Col: 8, Length: 4, Orientation: "vertical"},
	{Row: 6, Col: 6, Length: 3, Orientation: "vertical"},
	{Row: 6, Col: 8, Length: 3, Orientation: "vertical"},
	{Row: 8, Col: 1, Length: 2, Orientation: "horizontal"},
}
