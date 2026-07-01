"""Milestone 3: Circuit breaker — state transitions and timer reset."""
import subprocess


class TestMilestone3:
    def test_circuit_breaker(self):
        """Execute the circuit breaker TypeScript tests."""
        r = subprocess.run(
            ["/app/node_modules/.bin/tsx", "/tests/test_cb.ts"],
            capture_output=True, text=True, timeout=30,
        )
        assert r.returncode == 0, f"Circuit breaker tests failed:\n{r.stdout}\n{r.stderr}"
