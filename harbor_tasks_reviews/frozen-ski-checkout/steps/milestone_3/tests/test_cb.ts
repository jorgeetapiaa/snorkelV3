import { CircuitBreaker, GuardOpen } from '/app/utils/CircuitBreaker.js';

async function test_suspends_after_threshold(): Promise<void> {
  const cb = new CircuitBreaker(3, 30000, () => 1000000);
  for (let i = 0; i < 3; i++) { try { cb.execute(() => { throw new Error('fail'); }); } catch {} }
  if (cb.currentState !== 'suspended') throw new Error(`Expected suspended, got ${cb.currentState}`);
}

async function test_probes_after_timeout(): Promise<void> {
  let t = 1000000;
  const cb = new CircuitBreaker(1, 30000, () => t);
  try { cb.execute(() => { throw new Error('fail'); }); } catch {}
  t += 31000;
  const result = cb.execute(() => 'recovered');
  if (result !== 'recovered') throw new Error(`Expected 'recovered'`);
  if (cb.currentState !== 'active') throw new Error(`Expected active, got ${cb.currentState}`);
}

async function test_failed_probe_resets_timer(): Promise<void> {
  let t = 1000000;
  const cb = new CircuitBreaker(1, 30000, () => t);
  try { cb.execute(() => { throw new Error('fail'); }); } catch {}
  t += 31000;
  cb.evaluateState();
  const probeTime = t;
  try { cb.execute(() => { throw new Error('probe fail'); }); } catch {}
  if (cb.currentState !== 'suspended') throw new Error(`Expected suspended after failed probe`);
  t = probeTime + 15000;
  cb.evaluateState();
  if (cb.currentState !== 'suspended') throw new Error(`Should still be suspended 15s after probe`);
  t = probeTime + 31000;
  cb.evaluateState();
  if (cb.currentState !== 'probing') throw new Error(`Should be probing 31s after probe`);
}

async function test_execute_while_suspended_throws_guard_open(): Promise<void> {
  const cb = new CircuitBreaker(3, 30000, () => 1000000);
  for (let i = 0; i < 5; i++) {
    try { cb.execute(() => { throw new Error('fail'); }); } catch {}
  }
  if (cb.currentState !== 'suspended') throw new Error('Setup: expected suspended after 5 failures');
  let caught: unknown;
  try { cb.execute(() => 'noop'); } catch (e) { caught = e; }
  if (!(caught instanceof GuardOpen)) throw new Error(`Expected GuardOpen instance in suspended state, got: ${caught}`);
}

async function test_probe_is_single_use_per_window(): Promise<void> {
  let t = 1000000;
  const cb = new CircuitBreaker(1, 30000, () => t);
  for (let i = 0; i < 3; i++) { try { cb.execute(() => { throw new Error('fail'); }); } catch {} }
  if (cb.currentState !== 'suspended') throw new Error('Setup: expected suspended');
  t += 31000;
  try { cb.execute(() => { throw new Error('probe fail'); }); } catch (e) {
    if (e instanceof GuardOpen) throw new Error('First call after timeout should probe, not throw GuardOpen');
  }
  if (cb.currentState !== 'suspended') throw new Error('After failed probe, should be suspended');
  let secondThrew = false;
  try { cb.execute(() => 'noop'); } catch (e) {
    if (e instanceof GuardOpen) secondThrew = true;
  }
  if (!secondThrew) throw new Error('Second call immediately after failed probe must throw GuardOpen (probe timer must reset)');
}

async function test_success_resets_failure_counter(): Promise<void> {
  const cb = new CircuitBreaker(3, 30000, () => 1000000);
  for (let i = 0; i < 2; i++) { try { cb.execute(() => { throw new Error('fail'); }); } catch {} }
  if (cb.currentState !== 'active') throw new Error('Should still be active after 2 of 3 failures');
  cb.execute(() => 'ok');
  if (cb.currentState !== 'active') throw new Error('Should be active after a success');
  for (let i = 0; i < 2; i++) { try { cb.execute(() => { throw new Error('fail'); }); } catch {} }
  if (cb.currentState !== 'active') throw new Error('Should still be active with only 2 consecutive failures after counter reset');
  try { cb.execute(() => { throw new Error('fail'); }); } catch {}
  if (cb.currentState !== 'suspended') throw new Error(`Expected suspended after 3 consecutive failures post-reset, got ${cb.currentState}`);
}

const tests = [test_suspends_after_threshold, test_probes_after_timeout, test_failed_probe_resets_timer, test_execute_while_suspended_throws_guard_open, test_probe_is_single_use_per_window, test_success_resets_failure_counter];

async function main(): Promise<void> {
  let failed = 0;
  for (const t of tests) {
    try { await t(); console.log(`  ✓ ${t.name}`); }
    catch (e: any) { console.error(`  ✗ ${t.name}: ${e.message}`); failed++; }
  }
  if (failed > 0) { console.error(`\n${failed} test(s) failed`); process.exit(1); }
  console.log(`\n${tests.length} test(s) passed`);
}
main();
