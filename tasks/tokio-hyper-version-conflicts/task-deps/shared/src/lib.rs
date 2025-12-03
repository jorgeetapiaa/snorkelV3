use tokio::runtime::Runtime;

pub fn create_runtime() -> Runtime {
    Runtime::new().unwrap()
}

