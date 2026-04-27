// Starter stub for federated-learning-client-resource-allocator. Replace main's body with a real
// allocation algorithm that reads the input files and writes the required
// outputs to /app/task_file/output_data/.
use std::fs::{File, OpenOptions};
use std::io::{BufRead, BufReader, Write};

fn main() -> std::io::Result<()> {
    let input_dir  = "/app/task_file/input_data";
    let output_dir = "/app/task_file/output_data";

    let cl_path = format!("{}/fl_clients.jsonl", input_dir);
    let cl_file = File::open(&cl_path)?;
    let reader  = BufReader::new(cl_file);

    let out_alloc = format!("{}/client_allocations.jsonl", output_dir);
    let mut out = OpenOptions::new().create(true).write(true).truncate(true).open(&out_alloc)?;

    let mut sid: u32 = 1;
    for line in reader.lines() {
        let line = line?;
        if line.trim().is_empty() { continue; }
        let v: serde_json::Value = serde_json::from_str(&line).expect("parse client");
        let cid = v.get("client_id").and_then(|s| s.as_str()).unwrap_or("UNKNOWN").to_string();
        let rec = serde_json::json!({
            "client_id":                    cid,
            "enabled":                      false,
            "local_epochs_fraction":        0.0,
            "personalization_weight":       1.0,
            "gradient_clipping_threshold":  0.0,
            "sequence_id":                  sid,
            "round_tier":                   "FAST_ROUND"
        });
        writeln!(out, "{}", rec.to_string())?;
        sid += 1;
    }

    let summary = serde_json::json!({
        "strategy": "stub",
        "n_enabled_clients": 0
    });
    let out_sum = format!("{}/allocation_summary.json", output_dir);
    let mut s = File::create(&out_sum)?;
    s.write_all(summary.to_string().as_bytes())?;

    Ok(())
}
