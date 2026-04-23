use std::path::Path;

/// Surface inventory for workspace debugging commands.
pub fn surface_inventory(root: &Path) -> Vec<String> {
    let mut names = Vec::new();
    if let Ok(iter) = std::fs::read_dir(root) {
        for entry in iter.flatten() {
            if let Some(name) = entry.file_name().to_str() {
                names.push(name.to_string());
            }
        }
    }
    names.sort();
    names
}
