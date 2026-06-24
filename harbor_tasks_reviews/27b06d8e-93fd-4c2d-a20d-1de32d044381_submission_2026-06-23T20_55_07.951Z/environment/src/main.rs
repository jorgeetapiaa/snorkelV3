use clap::Parser;
use std::process;

mod config;
mod types;
mod overhead;
mod diminishing;
mod summary;
mod output;
mod utils;
mod validation;

#[derive(Parser)]
#[command(name = "kernel-bypass-overhead")]
struct Cli {
    #[arg(long)]
    input: String,
    #[arg(long)]
    config: String,
    #[arg(long)]
    output: String,
}

fn main() {
    let cli = Cli::try_parse().unwrap_or_else(|e| {
        eprintln!("{}", e);
        process::exit(1);
    });

    let cfg = config::load_config(&cli.config);
    let profile = types::load_profile(&cli.input);

    if let Err(e) = validation::validate_profile(&profile) {
        eprintln!("Validation error: {}", e);
        process::exit(1);
    }

    let workload_results = overhead::compute_overheads(&profile, &cfg);
    let report = summary::build_report(&workload_results, &cfg);
    output::write_report(&cli.output, &report);
}
