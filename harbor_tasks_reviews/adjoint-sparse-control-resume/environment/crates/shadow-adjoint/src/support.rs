pub fn accumulate_slot(total: &mut [f64], slot: usize, delta: f64) {
    if let Some(entry) = total.get_mut(slot) {
        *entry += delta;
    }
}
