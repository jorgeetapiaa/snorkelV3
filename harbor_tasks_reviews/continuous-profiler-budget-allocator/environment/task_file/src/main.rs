// Starter stub for continuous-profiler-budget-allocator. Replace main's body
// with a real allocation algorithm that reads the input files and writes
// the required outputs to /app/task_file/output_data/.
use std::fs::{File, OpenOptions};
use std::io::{BufRead, BufReader, Write};

fn main() -> std::io::Result<()> {
    let input_dir  = "/app/task_file/input_data";
    let output_dir = "/app/task_file/output_data";

    let cat_path = format!("{}/service_catalog.jsonl", input_dir);
    let cat_file = File::open(&cat_path)?;
    let reader   = BufReader::new(cat_file);

    let out_alloc = format!("{}/service_allocations.jsonl", output_dir);
    let mut out = OpenOptions::new().create(true).write(true).truncate(true).open(&out_alloc)?;

    let mut sid: u32 = 1;
    for line in reader.lines() {
        let line = line?;
        if line.trim().is_empty() { continue; }
        let v: serde_json::Value = serde_json::from_str(&line).expect("parse service");
        let svc_id = v.get("service_id").and_then(|s| s.as_str()).unwrap_or("UNKNOWN").to_string();
        let rec = serde_json::json!({
            "service_id":              svc_id,
            "enabled":                 false,
            "cpu_profile_sampling_hz": 0.0,
            "stack_depth_resolution":  1.0,
            "heap_profile_intensity":  0.0,
            "sequence_id":             sid,
            "profile_retention_tier":  "HOT_FLAME"
        });
        writeln!(out, "{}", rec.to_string())?;
        sid += 1;
    }

    let summary = serde_json::json!({
        "strategy": "stub",
        "n_enabled_services": 0
    });
    let out_sum = format!("{}/allocation_summary.json", output_dir);
    let mut s = File::create(&out_sum)?;
    s.write_all(summary.to_string().as_bytes())?;

    Ok(())
}
