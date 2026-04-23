pub fn describe(result: bool) -> &'static str {
    if result {
        "aligned"
    } else {
        "drift"
    }
}
