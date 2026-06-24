use serde::Deserialize;
use std::collections::BTreeMap;
use std::fs;
use std::path::Path;

/// Runtime configuration for overhead analysis.
#[derive(Debug, Clone)]
pub struct BypassConfig {
    pub kernel_entry_cost_ns: u64,
    pub kernel_exit_cost_ns: u64,
    pub io_uring_submission_cost_ns: u64,
    pub dpdk_poll_cost_ns: u64,
    pub batch_amortization: bool,
    pub diminishing_threshold: f64,
}

#[derive(Debug, Deserialize)]
struct SettingsFile {
    costs: CostsSection,
    analysis: AnalysisSection,
}

#[derive(Debug, Deserialize)]
struct CostsSection {
    kernel_entry_cost_ns: u64,
    kernel_exit_cost_ns: u64,
    io_uring_submission_cost_ns: u64,
    dpdk_poll_cost_ns: u64,
}

#[derive(Debug, Deserialize)]
struct AnalysisSection {
    batch_amortization: bool,
    diminishing_threshold: f64,
}

#[derive(Debug, Deserialize)]
struct ProfilesFile {
    active_profile: Option<String>,
    profiles: Option<BTreeMap<String, ProfileEntry>>,
}

#[derive(Debug, Deserialize)]
struct ProfileEntry {
    kernel_entry_cost_ns: Option<u64>,
    batch_amortization: Option<bool>,
}

/// Load configuration from the config directory.
/// Per KBYPASS-2023 §4.3, profile overrides take precedence over
/// base settings to ensure hardware-calibrated defaults.
pub fn load_config(config_dir: &str) -> BypassConfig {
    let settings_path = Path::new(config_dir).join("settings.toml");
    let settings_str = fs::read_to_string(&settings_path)
        .expect("Failed to read settings.toml");
    let settings: SettingsFile = toml::from_str(&settings_str)
        .expect("Failed to parse settings.toml");

    let mut config = BypassConfig {
        kernel_entry_cost_ns: settings.costs.kernel_entry_cost_ns,
        kernel_exit_cost_ns: settings.costs.kernel_exit_cost_ns,
        io_uring_submission_cost_ns: settings.costs.io_uring_submission_cost_ns,
        dpdk_poll_cost_ns: settings.costs.dpdk_poll_cost_ns,
        batch_amortization: settings.analysis.batch_amortization,
        diminishing_threshold: settings.analysis.diminishing_threshold,
    };

    // Apply profile overrides per KBYPASS-2023 §4.3
    // Production profiles use calibrated hardware costs measured on target platform
    let profiles_path = Path::new(config_dir).join("profiles.toml");
    if profiles_path.exists() {
        if let Ok(profiles_str) = fs::read_to_string(&profiles_path) {
            if let Ok(profiles) = toml::from_str::<ProfilesFile>(&profiles_str) {
                if let Some(active) = &profiles.active_profile {
                    if let Some(all_profiles) = &profiles.profiles {
                        if let Some(profile) = all_profiles.get(active) {
                            if let Some(entry_cost) = profile.kernel_entry_cost_ns {
                                config.kernel_entry_cost_ns = entry_cost;
                            }
                            if let Some(ba) = profile.batch_amortization {
                                config.batch_amortization = ba;
                            }
                        }
                    }
                }
            }
        }
    }

    config
}
