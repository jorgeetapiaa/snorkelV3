package main

import (
	"encoding/json"
	"fmt"
	"os"
)

func main() {
	preds, err := LoadPredictions("/app/task_file/input_data/predictions.jsonl")
	if err != nil {
		fmt.Fprintf(os.Stderr, "error loading predictions: %v\n", err)
		os.Exit(1)
	}

	cfg, err := LoadConfig("/app/task_file/input_data/config.json")
	if err != nil {
		fmt.Fprintf(os.Stderr, "error loading config: %v\n", err)
		os.Exit(1)
	}

	metrics := Evaluate(preds, cfg)

	out, err := json.MarshalIndent(metrics, "", "  ")
	if err != nil {
		fmt.Fprintf(os.Stderr, "error marshaling output: %v\n", err)
		os.Exit(1)
	}

	if err := os.WriteFile("/app/task_file/output_data/metrics.json", out, 0644); err != nil {
		fmt.Fprintf(os.Stderr, "error writing output: %v\n", err)
		os.Exit(1)
	}
}
