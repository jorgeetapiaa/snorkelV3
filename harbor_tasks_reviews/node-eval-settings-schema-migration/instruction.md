We had a quick-and-dirty Node settings pipeline that now needs a production-safe migration. You get a security note at `/app/eval_description.txt` and a tarball at `/app/vulnerable_project.tar.gz`. Extract it and produce a patched project at `/app/project/`.

The app currently loads settings from text, normalizes legacy fields, applies env overrides, and returns a final config. Right now this flow is unsafe and inconsistent.

Make it safe and deterministic while keeping backward compatibility:
- No dynamic code execution from untrusted input.
- Extract the tarball and keep the project module layout under `/app/project/` with these verifier entry points present:
  - `app.js`
  - `settings_loader.js`
  - `settings_migrator.js`
  - `policy.js`
- Export `resolveEffectiveSettings(settingsText, envText)` from `app.js`. Both arguments are the raw values passed in by callers: `settingsText` is the file/settings payload as a string; `envText` is a string containing JSON that maps env-style keys to override values (may be empty string for no overrides). The verifier `require`s `./app` and calls this function with those two arguments.
- Support legacy aliases (`uiTheme`, `refreshSeconds`, `telemetryEnabled`, `telemetrySampleRate`) and normalize to:
  - `theme`
  - `refreshIntervalSec`
  - `telemetry.enabled`
  - `telemetry.sampleRate`
- Final config must contain exactly:
  - `theme`: `light` or `dark`
  - `refreshIntervalSec`: integer 1..3600
  - `telemetry.enabled`: boolean
  - `telemetry.sampleRate`: number in [0, 1]
- Do not fill in missing required fields with defaults. After parsing, every required value must be present either as canonical keys or via the legacy aliases above. Payloads that omit required settings (including `{}`) are malformed and must be rejected (not treated as “use defaults”). Depending on where validation fails, missing values may surface as `E_SCHEMA:` (for schema/enum-like checks, including `{}`) or `E_TYPE:` (when a required field reaches type validation as `undefined`).
- Reject malformed payloads, unknown keys, wrong types, and out-of-range values with deterministic error codes/messages.
- All thrown errors must have a `message` that starts with exactly one of these prefixes (prefix + `:` + detail):
  - `E_PARSE:` for invalid JSON input or non-string `settingsText` / `envText` inputs
  - `E_SCHEMA:` for invalid overall structure, missing required fields, or invalid enum-like values (e.g. theme not `light`/`dark`)
  - `E_TYPE:` for fields that exist but have the wrong JavaScript type
  - `E_RANGE:` for numeric values outside allowed bounds
  - `E_UNKNOWN_KEY:` for unrecognized top-level keys (including pollution keys like `__proto__`)
- Apply env overrides (if present) with higher precedence than file settings. Parse `envText` as JSON; its values are strings unless noted. Honor these keys when present:
  - `APP_THEME` → overrides `theme`
  - `APP_REFRESH_INTERVAL_SEC` → overrides `refreshIntervalSec` (coerce to integer)
  - `APP_TELEMETRY_ENABLED` → overrides `telemetry.enabled` (only the string literals `"true"` or `"false"`)
  - `APP_TELEMETRY_SAMPLE_RATE` → overrides `telemetry.sampleRate` (coerce to a finite number)
- Block prototype pollution and code-injection style payloads.

The verifier imports and executes the project code under `/app/project/`; only behavior matters.

