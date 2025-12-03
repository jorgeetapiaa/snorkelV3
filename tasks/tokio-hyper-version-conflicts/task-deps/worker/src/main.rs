use hyper::body::HttpBody;
use futures::StreamExt;

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error>> {
    // Simple worker that uses shared runtime
    let _runtime = shared::create_runtime();
    Ok(())
}

