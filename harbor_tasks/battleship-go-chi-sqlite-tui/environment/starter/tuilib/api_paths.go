package tuilib

import "fmt"

const (
	PathHealth    = "/health"
	PathRegister  = "/register"
	PathGames     = "/games"
	PathScores    = "/scores"
)

func PathGame(gameID string) string {
	return fmt.Sprintf("/games/%s", gameID)
}

func PathGameJoin(gameID string) string {
	return fmt.Sprintf("/games/%s/join", gameID)
}

func PathGamePlace(gameID string) string {
	return fmt.Sprintf("/games/%s/place", gameID)
}

func PathGameShots(gameID string) string {
	return fmt.Sprintf("/games/%s/shots", gameID)
}

func PathGameHistory(gameID string) string {
	return fmt.Sprintf("/games/%s/history", gameID)
}
