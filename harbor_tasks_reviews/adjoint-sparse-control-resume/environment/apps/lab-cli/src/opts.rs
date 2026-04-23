use std::path::PathBuf;

use clap::{Parser, Subcommand};

#[derive(Parser)]
#[command(name = "phase-entry", version)]
pub struct Cli {
    #[command(subcommand)]
    pub command: Commands,
}

#[derive(Subcommand)]
pub enum Commands {
    /// Compare waveform digest against ledger expectations.
    #[command(name = "forward-scan")]
    ForwardScan {
        #[arg(long)]
        storage: PathBuf,
    },
    /// Integrate using scenario controls.
    #[command(name = "replay-energy")]
    ReplayEnergy {
        #[arg(long)]
        scenario: PathBuf,
    },
    /// Emit sensitivity JSON using storage + scenario.
    #[command(name = "emit-sensitivity")]
    EmitSensitivity {
        #[arg(long)]
        storage: PathBuf,
        #[arg(long)]
        scenario: PathBuf,
        #[arg(long)]
        output: PathBuf,
    },
}
