use std::path::Path;

pub fn bundle_file_names() -> [&'static str; 3] {
    ["ledger.meta", "waveform.json", "catalog.json"]
}

pub fn expected_roots(base: &Path) -> Vec<std::path::PathBuf> {
    vec![
        base.join("ledger.meta"),
        base.join("waveform.json"),
        base.join("catalog.json"),
    ]
}
