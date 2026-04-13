use crate::output::OutputFormat;
use std::env;

pub struct Args {
    pub archive_path: String,
    pub output_path: String,
    pub format: OutputFormat,
}

pub fn parse_args() -> Args {
    let args: Vec<String> = env::args().collect();

    let mut archive_path = String::from("/app/data/test.archive");
    let mut output_path = String::from("/app/data/results.json");
    let mut format = OutputFormat::Json;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--archive" | "-a" => {
                i += 1;
                if i < args.len() {
                    archive_path = args[i].clone();
                }
            }
            "--output" | "-o" => {
                i += 1;
                if i < args.len() {
                    output_path = args[i].clone();
                }
            }
            "--format" | "-f" => {
                i += 1;
                if i < args.len() {
                    format = match args[i].as_str() {
                        "csv" => OutputFormat::Csv,
                        _ => OutputFormat::Json,
                    };
                }
            }
            "--help" | "-h" => {
                print_usage();
                std::process::exit(0);
            }
            other => {
                if !other.starts_with('-') && i == 1 {
                    archive_path = other.to_string();
                } else {
                    eprintln!("Unknown option: {}", other);
                    print_usage();
                    std::process::exit(1);
                }
            }
        }
        i += 1;
    }

    Args {
        archive_path,
        output_path,
        format,
    }
}

fn print_usage() {
    eprintln!("Usage: crc-verifier [OPTIONS] [ARCHIVE]");
    eprintln!();
    eprintln!("Options:");
    eprintln!("  -a, --archive <PATH>   Archive file path (default: /app/data/test.archive)");
    eprintln!("  -o, --output <PATH>    Output file path (default: /app/data/results.json)");
    eprintln!("  -f, --format <FMT>     Output format: json or csv (default: json)");
    eprintln!("  -h, --help             Show this message");
}
