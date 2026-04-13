mod archive;
mod crc;
mod cli;
mod output;
mod error;

use std::process;

fn main() {
    let args = cli::parse_args();

    let result = match archive::verify_archive(&args.archive_path) {
        Ok(results) => results,
        Err(e) => {
            eprintln!("Error: {}", e);
            process::exit(1);
        }
    };

    if let Err(e) = output::write_results(&result, &args.output_path, args.format) {
        eprintln!("Error writing output: {}", e);
        process::exit(1);
    }

    let passed = result.iter().filter(|r| r.status == output::Status::Pass).count();
    let failed = result.iter().filter(|r| r.status == output::Status::Fail).count();
    eprintln!("{} entries checked: {} passed, {} failed", result.len(), passed, failed);
}
