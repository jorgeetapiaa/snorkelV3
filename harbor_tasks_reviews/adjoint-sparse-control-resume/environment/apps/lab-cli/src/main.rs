mod logging;
mod opts;

use std::fs;
use std::path::PathBuf;

use anyhow::{Context, Result};
use clap::Parser;
use serde_json::json;
use tile_cache::load_storage_layout;
use shadow_integrate::forward_evolve;
use shadow_types::{ScenarioBundle, HydrationRole};
use shadow_validate::forward_digest_ok;

use crate::opts::Cli;

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.command {
        opts::Commands::ForwardScan { storage } => {
            println!("{}", logging::banner("forward-scan"));
            let ok = forward_digest_ok(&storage)?;
            println!("{}", if ok { "ok" } else { "mismatch" });
            if !ok {
                std::process::exit(2);
            }
        }
        opts::Commands::ReplayEnergy { scenario } => {
            let bundle = read_scenario(&scenario)?;
            let final_x = forward_evolve(&bundle)?;
            println!("{final_x:.12}");
        }
        opts::Commands::EmitSensitivity {
            storage,
            scenario,
            output,
        } => {
            let bundle = read_scenario(&scenario)?;
            bundle
                .validate_shapes()
                .map_err(anyhow::Error::msg)?;
            let layout = load_storage_layout(&storage)?;
            let catalog_present = layout.catalog_path.is_some();
            let final_x = forward_evolve(&bundle)?;
            let grad = shadow_adjoint::sensitivity_vector(
                &bundle,
                &layout.tape,
                HydrationRole::Sensitivity,
                catalog_present,
                final_x,
            )?;
            let payload = json!({
                "scenario_id": bundle.scenario_id,
                "dimension": bundle.dimension,
                "final_x": final_x,
                "gradient": grad,
            });
            fs::write(&output, serde_json::to_vec_pretty(&payload)?)
                .with_context(|| format!("write {}", output.display()))?;
        }
    }
    Ok(())
}

fn read_scenario(path: &PathBuf) -> Result<ScenarioBundle> {
    let raw = fs::read_to_string(path).with_context(|| format!("read {}", path.display()))?;
    Ok(serde_json::from_str(&raw)?)
}
