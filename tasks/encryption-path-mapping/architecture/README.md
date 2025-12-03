# Architecture inputs

This task models a small microservice footprint. All inputs live under `/app/architecture/` inside the container:

- `services.yaml`: logical services with outbound connections and their in-transit encryption settings (the `encryption.in_transit` field is the mechanism to copy into the mapping).
- `datastores.yaml`: storage targets and whether they are encrypted at rest (`encryption_at_rest.enabled` and `mechanism`).
- `flows.yaml`: trust-boundary data flows. Only entries with `include_in_mapping: true` must appear in `/app/encryption_path_map.csv`. Flows may specify `ultimate_destination` to indicate the datastore that ultimately stores the data (use this for at-rest encryption); if absent, use `destination`. Flows may also carry `environment` metadata for policy checks (e.g., prod paths requiring mTLS).

Agents should derive `encryption_in_transit` and `in_transit_mechanism` from the matching `source` service’s outbound entry to the `destination`. If no outbound entry exists or `encryption.in_transit` is `none`, treat the path as unencrypted. At-rest values come from the `ultimate_destination` datastore when present, otherwise the `destination`.
