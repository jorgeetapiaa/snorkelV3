use std::path::Path;

use tile_cache::{checksum_steps, load_storage_layout};
use shadow_types::ShadowResult;

pub fn forward_digest_ok(root: &Path) -> ShadowResult<bool> {
    let layout = load_storage_layout(root)?;
    let digest = checksum_steps(&layout.tape.stages);
    Ok(digest == layout.ledger.header.replay_digest)
}
