# Introduce `tomllib` Preconfigured Converter

## Summary

Add a new preconfigured converter module at `cattrs.preconf.tomllib` that provides a `TomllibConverter`, a `configure_converter` function, and a `make_converter` factory for working with Python's built-in `tomllib` (or the backport `tomli`) and the `tomli-w` writing library.

## Symptoms / Current Behavior

The `cattrs` library currently has no preconfigured converter for TOML using the standard library's `tomllib` module. While a `tomlkit` converter exists, there is no lightweight option that leverages `tomllib` (available since Python 3.11) for reading and `tomli-w` for writing. Attempting to import `from cattrs.preconf.tomllib import make_converter` will raise an `ImportError`.

## Expected Behavior

After implementation:

- `from cattrs.preconf.tomllib import make_converter` should work and return a `TomllibConverter` instance.
- The converter should support roundtrip serialization: `converter.dumps(obj)` produces a TOML string (via `tomli-w`), and `converter.loads(toml_string, TargetClass)` parses it back (via `tomllib`/`tomli`).
- The converter should handle all standard cattrs types including bytes, sets, tuples, mappings, enums, datetimes, dates, and unions.
- The `unstruct_collection_overrides` parameter should work — e.g., passing `{Set: sorted}` should cause set-like fields (fields named `"a_set"`, `"a_mutable_set"`, `"a_frozenset"` in the unstructured output) to be sorted lists.

## Requirements

### Module Location and Exports
- Create the module at `src/cattrs/preconf/tomllib.py`.
- The module must export: `TomllibConverter`, `configure_converter`, and `make_converter`.
- The import path `from cattrs.preconf.tomllib import make_converter` must work.

### `TomllibConverter` Class
- Subclass of `cattrs.converters.Converter`.
- Must have a `loads(self, data: str, cl: type[T]) -> T` method that parses TOML using `tomllib.loads` (or `tomli.loads` on Python < 3.11) and structures the result.
- Must have a `dumps(self, obj, unstructure_as=None, **kwargs) -> str` method that unstructures the object and serializes to TOML using `tomli_w.dumps`. This method should only be defined if `tomli_w` is available.

### `configure_converter` Function
- Accepts a `BaseConverter` instance.
- Registers the following hooks:
  - **bytes**: Serialized as base85-encoded strings (using `base64.b85encode`/`b85decode`).
  - **Sets**: Serialized as lists and deserialized back into sets.
  - **Tuples**: Serialized as lists and deserialized back into tuples.
  - **Mapping keys**: Coerced to strings when unstructuring (since TOML only supports string keys). String enum keys should use their `_value_` attribute. Bytes keys should be base85-encoded.
  - **datetime**: Passed through without unstructuring (identity hook); structured with validation.
  - **date**: Passed through without unstructuring; structured from ISO format strings or date objects.
  - **Unions**: Configure `Union[str, int, float, bool]` as passthrough using `configure_union_passthrough`.

### `make_converter` Factory
- Decorated with the `wrap(TomllibConverter)` pattern (same as other preconf converters).
- Sets default `unstruct_collection_overrides` to map `Set` → `list` and `tuple` → `list` (can be overridden by caller).
- Creates a `TomllibConverter`, calls `configure_converter` on it, and returns it.
- Must support the `unstruct_collection_overrides` keyword argument for custom collection handling.

### Optional Dependency Configuration
- Add a `tomllib` optional dependency group in `pyproject.toml`:
  - `tomli>=1.1.0` for Python < 3.11
  - `tomli-w>=1.1.0` for TOML writing support

### Import Fallback
- Use `tomllib.loads` from the standard library when available (Python 3.11+).
- Fall back to `tomli.loads` for earlier Python versions.
- Import `tomli_w.dumps` with a fallback to `None` if not installed.

## Constraints

- Do not modify any test files. Only modify implementation code and configuration.
- Follow the same patterns used by existing preconf converters (e.g., `tomlkit.py`, `json.py`).
