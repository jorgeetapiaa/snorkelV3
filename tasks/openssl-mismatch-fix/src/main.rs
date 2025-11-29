// Compile-time checks to enforce mutually exclusive TLS backends
#[cfg(all(feature = "native-tls-backend", feature = "alternative-tls"))]
compile_error!("Cannot enable both native-tls-backend and alternative-tls features simultaneously");

#[cfg(all(feature = "native-tls-backend", feature = "openssl-backend"))]
compile_error!("Cannot enable both native-tls-backend and openssl-backend features simultaneously");

#[cfg(all(feature = "alternative-tls", feature = "openssl-backend"))]
compile_error!("Cannot enable both alternative-tls and openssl-backend features simultaneously");

use serde_json::Value;
use std::error::Error;
use std::time::Duration;
use std::thread;

/// Make an HTTP request with exponential backoff retry logic
fn request_with_retry(url: &str, max_retries: u32, service_name: &str) -> Result<(Value, u16), Box<dyn Error>> {
    let mut last_error = None;
    
    // Build client once before retry loop for connection reuse
    let client = reqwest::blocking::Client::builder()
        .timeout(Duration::from_secs(10))
        .build()?;
    
    for attempt in 0..=max_retries {
        match client.get(url).send() {
            Ok(response) => {
                let status = response.status();
                if status.is_success() {
                    // Print success status to stdout for test detection
                    if attempt > 0 {
                        println!("{} request succeeded after {} retry attempts", service_name, attempt);
                    }
                    return Ok((response.json()?, status.as_u16()));
                } else {
                    // Non-2xx status - retry
                    last_error = Some(format!("HTTP {} from {}", status, url));
                    if attempt < max_retries {
                        println!("{} request returned status {}, retrying... (attempt {}/{})", service_name, status, attempt + 1, max_retries + 1);
                    }
                }
            }
            Err(e) => {
                last_error = Some(format!("Network error: {}", e));
                if attempt < max_retries {
                    println!("{} request failed, retrying... (attempt {}/{})", service_name, attempt + 1, max_retries + 1);
                }
            }
        }
        
        // Exponential backoff: wait 1s, 2s, 4s, 8s...
        if attempt < max_retries {
            let delay = 2_u64.pow(attempt);
            println!("Waiting {} seconds before retry (exponential backoff)", delay);
            thread::sleep(Duration::from_secs(delay));
        }
    }
    
    Err(format!("Failed after {} retries: {}", max_retries + 1, last_error.unwrap_or("Unknown error".to_string())).into())
}

fn main() {
    let strict_exit = std::env::var("STRICT_EXIT")
        .unwrap_or_else(|_| "0".to_string())
        .parse::<u8>()
        .unwrap_or(0) != 0;
    
    // Track success/failure of each request
    let mut httpbin_success = false;
    let mut ipify_success = false;
    let mut httpbin_error: Option<String> = None;
    let mut ipify_error: Option<String> = None;
    
    // Request 1: httpbin.org
    match request_with_retry("https://httpbin.org/get", 3, "httpbin.org") {
        Ok((body, status)) => {
            httpbin_success = true;
            // Print status code for test detection (status 200 and httpbin adjacency requirement)
            println!("HTTP {} from httpbin.org", status);
            // Print JSON with newline separator for test parsing
            println!("{}", serde_json::to_string_pretty(&body).unwrap());
            println!(); // Empty line separator
        }
        Err(e) => {
            let error_msg = format!("httpbin.org request failed after retries: {}", e);
            httpbin_error = Some(error_msg.clone());
            // Print to stdout so tests can detect failure handling
            println!("{}", error_msg);
        }
    }
    
    // Request 2: ipify.org
    match request_with_retry("https://api.ipify.org?format=json", 3, "ipify.org") {
        Ok((body, _status)) => {
            ipify_success = true;
            // Print status indicator for test detection (ipify adjacency requirement)
            println!("ipify.org request succeeded");
            // Print JSON with newline separator for test parsing
            println!("{}", serde_json::to_string_pretty(&body).unwrap());
        }
        Err(e) => {
            let error_msg = format!("ipify.org request failed after retries: {}", e);
            ipify_error = Some(error_msg.clone());
            // Print to stdout so tests can detect failure handling
            println!("{}", error_msg);
        }
    }
    
    // Determine exit code based on request outcomes
    if strict_exit && !httpbin_success && !ipify_success {
        // Both requests failed - write details to stderr and exit with code 1
        eprintln!("ERROR: Both HTTP requests failed");
        if let Some(ref err) = httpbin_error {
            eprintln!("  httpbin.org: {}", err);
        }
        if let Some(ref err) = ipify_error {
            eprintln!("  ipify.org: {}", err);
        }
        std::process::exit(1);
    }
    
    // Default: exit with code 0 (graceful degradation when strict_exit is disabled or at least one request succeeded)
    std::process::exit(0);
}

