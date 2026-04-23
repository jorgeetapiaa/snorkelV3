use std::fs;
use std::path::{Path, PathBuf};

use shadow_types::{CompressedStep, ControlTape, ShadowResult};

use crate::ledger::{LedgerFootprint, LedgerHeader};

pub struct StorageLayout {
    pub root: PathBuf,
    pub tape: ControlTape,
    pub ledger: LedgerFootprint,
    pub catalog_path: Option<PathBuf>,
}

pub fn load_storage_layout(root: &Path) -> ShadowResult<StorageLayout> {
    let wf = root.join("waveform.json");
    let raw = fs::read_to_string(&wf)?;
    let tape: ControlTape = serde_json::from_str(&raw)?;
    let lm = root.join("ledger.meta");
    let ledger_raw = fs::read_to_string(&lm)?;
    let header: LedgerHeader = serde_json::from_str(&ledger_raw)?;
    let ledger = LedgerFootprint { header };
    let catalog_path = {
        let candidate = root.join("catalog.json");
        if candidate.exists() {
            Some(candidate)
        } else {
            None
        }
    };
    Ok(StorageLayout {
        root: root.to_path_buf(),
        tape,
        ledger,
        catalog_path,
    })
}

/// Regenerate ledger digest for a tape (oracle helper; not shipped to solver output).
pub fn summarize_tape(tape: &ControlTape) -> String {
    let mut payload = String::new();
    for stage in &tape.stages {
        let mut pairs = stage.pairs.clone();
        pairs.sort_by(|a, b| a.0.cmp(&b.0));
        for (slot, val) in pairs {
            payload.push_str(&format!("{slot}:{val:.9};"));
        }
        payload.push('|');
    }
    format!("{:x}", md5_digest(&payload))
}

fn md5_digest(input: &str) -> u128 {
    // tiny stable hash without adding openssl dep
    let mut hash: u128 = 5381;
    for ch in input.bytes() {
        hash = hash.wrapping_mul(33).wrapping_add(ch as u128);
    }
    hash
}

/// Build a deterministic checksum string used by forward validation utilities.
pub fn checksum_steps(stages: &[CompressedStep]) -> String {
    let tape = ControlTape {
        stages: stages.to_vec(),
    };
    summarize_tape(&tape)
}
