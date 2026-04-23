pub fn clamp_step(dt: f64, max_dt: f64) -> f64 {
    dt.min(max_dt)
}
