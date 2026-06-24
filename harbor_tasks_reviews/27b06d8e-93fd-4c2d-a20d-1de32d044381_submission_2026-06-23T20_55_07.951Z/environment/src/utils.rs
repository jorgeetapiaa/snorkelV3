/// Utility functions for the kernel bypass overhead quantifier.
use std::collections::BTreeMap;

/// Round a floating-point value to 6 decimal places.
/// Per KBYPASS-2023 §7.1, all metrics use 6-digit precision
/// to avoid floating-point display artifacts.
pub fn round6(v: f64) -> f64 {
    (v * 1_000_000.0).round() / 1_000_000.0
}

/// Build a sorted map from workload names to their bypass modes.
pub fn build_mode_map(names: &[String], modes: &[String]) -> BTreeMap<String, String> {
    let mut map = BTreeMap::new();
    for (name, mode) in names.iter().zip(modes.iter()) {
        map.insert(name.clone(), mode.clone());
    }
    map
}
