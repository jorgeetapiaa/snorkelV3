# Review report: hmac-sha384-jwt-cli

Status: REQUEST CHANGES.

Task location: `correction_review/85fd8686-8c1f-4b0d-a7dd-9e49f686ec20_submission/hmac-sha384-jwt-cli`

## Summary

This task asks the agent to build an HS384 JWT CLI with configuration management, SQLite-backed token state, key rotation, migration, status reporting, and recovery. The package does not include README.md, eval output, or an equivalent flag-reason artifact, so the original flag reason could not be quoted from the submitted files. The supported oracle run passed the current verifier with reward 1.0, but static review and the LLMaJ check found that the verifier and oracle do not cover or implement several explicit instruction requirements deeply enough. The correction is therefore not ready to accept as valid as-is.

## Blocking issues

1. `tests/test_outputs.py` does not verify several explicit requirements from `instruction.md`. The instructions require exact initial configuration keys and values, exact JWT claims including `iat`, status JSON keys including `current_key_age_hours` and `old_keys_count`, and a secret key of at least 48 bytes. The verifier only checks two config fields, checks `username`, `exp`, and `jti` but not `iat`, omits two required status keys, and never asserts secret-key length. Strengthen the verifier to assert these stated behaviors without editing `instruction.md`.

2. `tests/test_outputs.py` only nominally exercises several advanced behaviors promised by the task. The key-rotation test checks immediate backward compatibility but not the stated 24-hour transition window or old-key retention limits, the recovery test runs `recover` against a healthy system rather than corrupting or repairing database state, `test_concurrent_operations` runs sequential subprocess calls rather than concurrent access, and configuration testing does not verify invalid updates are rejected. Add deterministic tests for these requirements, or document the task as unfixable if the intended behavior cannot be verified without changing the prompt.

3. `solution/solve.sh` mirrors the shallow verifier instead of fully solving the task as written. The generated CLI prints a recovery success message without performing log-based recovery from database corruption, does not implement meaningful shared-resource concurrency protection, and does not enforce the complete 24-hour old-key lifecycle beyond storing an `expires_at` timestamp and checking it during verification. Update the oracle so it honestly implements the behaviors in `instruction.md` and passes the strengthened verifier.

4. `environment/Dockerfile` installs test-only dependencies into the agent image. The Dockerfile installs `pytest==8.4.1` and `pytest-json-ctrf==0.3.5` alongside `PyJWT==2.8.0`, while `tests/test.sh` only invokes pytest and does not install those test dependencies at verifier runtime. Move test-only dependencies out of the image and into the test runner so the agent environment contains only dependencies needed for the task implementation.

## Medium / low findings

1. `tests/test_outputs.py` uses `time.sleep(2)` in `test_verify_expired_token`. This is not the main blocker, but the expiration check can be made more deterministic by generating an already-expired token or using a negative expiration window instead of a fixed sleep.

## Validation reviewed

The submitter reported a raw Docker build, raw container oracle run, and raw pytest run with all tests passing, but those commands are not the supported correction-review validation path. I ran the supported oracle wrapper:

`./scripts_bash/harbor-run-auto-increment.sh --agent oracle --path correction_review/85fd8686-8c1f-4b0d-a7dd-9e49f686ec20_submission/hmac-sha384-jwt-cli --job-name oracle-hmac-sha384-jwt-cli-review`

It completed successfully as job `oracle-hmac-sha384-jwt-cli-review1` with 1 trial, 0 exceptions, mean reward 1.0, and results in `jobs/oracle-hmac-sha384-jwt-cli-review1/result.json`.

The LLMaJ check was also reviewed from `output-hmac-sha384-jwt-cli-review.json` / terminal output. It failed `Behavior In Tests` for the same missing verifier coverage described above: missing checks for `iat`, minimum secret-key length, complete status fields, exact initial config values, the 24-hour old-key compatibility window, database-corruption recovery, actual concurrent access, and invalid configuration rejection. It also failed `Test Deps In Image` because `pytest` and `pytest-json-ctrf` are installed in `environment/Dockerfile` instead of by `tests/test.sh`.

## Overall recommendation

NEEDS REVISION. The current verifier can pass while omitting several stated requirements, the oracle does not fully implement the recovery, concurrency, and old-key lifecycle behavior described in the prompt, and the Dockerfile bakes test-only dependencies into the agent image.

## Summary by category

Alignment

1. Instructions not tested

test_system_initialization, test_token_structure, test_system_status, test_secret_key_file_exists
The verifier does not assert all exact configuration keys and values, the required `iat` claim, the `current_key_age_hours` and `old_keys_count` status fields, or the minimum secret-key length.

test_backward_compatibility_after_rotation, test_error_recovery, test_concurrent_operations, test_configuration_management
The verifier does not deterministically test the 24-hour old-key transition behavior, recovery from database corruption, actual concurrent shared-resource access, or rejection of invalid configuration changes.

2. Excessive test coverage

none

Verifier

test_verify_expired_token
The test uses a fixed two-second sleep to prove expiration. Prefer a deterministic expired-token setup so the verifier does not depend on timing.

Dockerfile

environment/Dockerfile
The Dockerfile installs `pytest==8.4.1` and `pytest-json-ctrf==0.3.5`, which are test-only dependencies. Move them to `tests/test.sh` and keep only implementation dependencies such as `PyJWT==2.8.0` in the image.

Task files and assets

none

task.toml

none

Oracle solution

solution/solve.sh
The generated CLI does not perform real log-based recovery from database corruption, does not implement meaningful concurrency protection, and only partially represents the required old-key lifecycle.

Validation and submission notes

eval output artifact
The package contains no README.md, eval .txt, or equivalent eval-output artifact, so the original flag reason could not be reviewed from the package itself.

LLMaJ check
The LLMaJ check failed `Behavior In Tests` and `Test Deps In Image`. These failures align with the missing verifier coverage and Dockerfile dependency findings listed above.

Other

none
