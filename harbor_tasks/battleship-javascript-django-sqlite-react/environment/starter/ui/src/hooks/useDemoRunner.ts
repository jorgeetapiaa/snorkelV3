import { useState, useCallback } from "react";

/**
 * Scaffold for the Run demo control: register, create/join, place, fire loop.
 * When updating the grid from shot history, use displaySymbolForShotResult in
 * ../constants so hit/sink -> X, miss -> O, unfired stays water (.).
 */
export function useDemoRunner() {
  const [busy, setBusy] = useState(false);
  const run = useCallback(async () => {
    setBusy(true);
    try {
      // Implement automated two-player demo against the API.
    } finally {
      setBusy(false);
    }
  }, []);
  return { busy, run };
}
