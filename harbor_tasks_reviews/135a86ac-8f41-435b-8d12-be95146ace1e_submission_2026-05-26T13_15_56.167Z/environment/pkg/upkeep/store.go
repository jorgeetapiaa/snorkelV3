package upkeep

import "path/filepath"

func StageDir(root string) string {
	return filepath.Join(root, "stage")
}
