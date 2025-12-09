You are analyzing a multi-tenant SaaS environment with a central IdP and
cross-tenant trust. Your job is to reconstruct "lateral corridors" where a
single canonical user moves from an origin tenant into other tenants via
SAML assertions and trust links, then performs activity in a high-value
target tenant.

Inputs are:

- /app/logs/idp_auth.jsonl
- /app/logs/saml_assertions.jsonl
- /app/logs/cloud_role_assignments.jsonl
- /app/logs/session_activity.jsonl
- /app/logs/cross_tenant_trust.jsonl
- /app/logs/device_inventory.jsonl
- /app/logs/ip_geo_asn.jsonl
- /app/logs/tenant_aliases.jsonl
- /app/logs/meta_policies.json

You must not modify any inputs. Tests will verify that these log files are
immutable via SHA-256 digests.

Canonicalization and identity rules:

1. Tenant IDs in all logs must be normalized using the tenant alias log at
   /app/logs/tenant_aliases.jsonl.

   - Each object in /app/logs/tenant_aliases.jsonl has:
     - canonical_tenant_id: the canonical ID.
     - aliases: an array of alternative representations.
   - For any tenant string t in the logs:
     - If t appears in aliases for exactly one canonical_tenant_id, map to
       that canonical ID.
     - If t appears in aliases for multiple canonical IDs, map to the
       lexicographically smallest canonical_tenant_id.
     - If t does not appear in aliases at all, treat it as its own canonical
       tenant ID.
   - Canonicalization is not recursive: treat canonical_tenant_id values
     themselves as final, not as aliases that must be looked up again.
   - Apply tenant canonicalization consistently to every tenant field
     (e.g., tenant_id, issuer_tenant, target_tenant, from_tenant,
     to_tenant) as you ingest logs, so all later joins and comparisons use
     canonical IDs only.
   - Example:
     - Suppose /app/logs/tenant_aliases.jsonl contains:
       - canonical_tenant_id = "tenant-alpha", aliases = ["TENANT-ALPHA", "t1"]
       - canonical_tenant_id = "tenant-beta", aliases = ["TENANT-BETA", "t1"]
     - The ambiguous alias "t1" appears in both entries. Because
       "tenant-alpha" < "tenant-beta" lexicographically, "t1" must always
       canonicalize to "tenant-alpha".

2. User IDs:

   - If a user identifier contains '@', lowercase the entire string.
   - Otherwise, treat it as already canonical.

3. IP canonicalization:
   - All IPv4 addresses must be represented in canonical dotted-quad form
     with no leading zeros in /app/output/lateral_corridors.json.
   - Use the idp_auth.ip field (from /app/logs/idp_auth.jsonl) as the source
     of the IP address. If an IP cannot be parsed as IPv4 (four decimal
     octets, each 0–255), the row is skipped and counted as invalid for
     /app/logs/idp_auth.jsonl.
   - ip_geo_asn.ip_canonical values (from /app/logs/ip_geo_asn.jsonl) are
     already canonical and must be used as-is.

Session and device stitching:

4. A session is defined by session_id:

   - Link idp_auth, saml_assertions, and session_activity on session_id.
   - A session has exactly one origin tenant from its idp_auth row.

5. Device resolution:
   - For each session, attach device metadata by matching idp_auth.device_id
     to device_inventory.device_id.
   - If there is no matching device, device_id and device metadata may be
     null in the output; this is not an error.

Temporal rules:

6. Parse timestamps as ISO8601 with 'Z' or an explicit offset.

   - Rows with malformed timestamps are skipped and counted in invalid_rows
     for their respective file.

7. Session validity:

   - For any session_activity row to be considered, its ts must satisfy:
     0 <= (activity_ts - auth_ts) <= 24 hours.
     Otherwise, the activity row is ignored and counted as invalid for
     /app/logs/session_activity.jsonl.

8. Trust state:

   - cross_tenant_trust events (from /app/logs/cross_tenant_trust.jsonl)
     are processed in time order per from_tenant→to_tenant pair (after
     tenant canonicalization).
   - At time t, trust is active if the last status before or at t is
     "active" and has not been superseded by a later "revoked".
   - trust_type for a hop must come from the same event that establishes the
     active trust at that time.
   - Rows with malformed timestamps in /app/logs/cross_tenant_trust.jsonl
     are skipped and counted as invalid.

9. Role assignment state:
   - cloud_role_assignments events (from /app/logs/cloud_role_assignments.jsonl)
     are processed in time order per (tenant_id, principal_id) using
     canonical tenant IDs and canonical user IDs.
   - At time t, the set of effective roles is the result of applying all
     add/remove actions with ts <= t.
   - Rows with malformed timestamps are skipped and counted as invalid.

Corridor definition:

10. A lateral corridor is defined for a canonical user_id as:

    - Origin tenant: normalized tenant from the user's initial idp_auth.
    - Path of one or more cross-tenant hops where:
      - Each hop is supported by an active trust edge and a SAML assertion.
      - Each SAML assertion must map the same canonical user into a target
        tenant.
    - Anchor activity:
      - At least one valid session_activity row must exist in the final
        target tenant for the same session_id and user.
    - Single-tenant activity (no cross-tenant hop) must not produce a
      corridor.

11. Maximum hops per corridor is 4. Cycles in the trust graph must be
    detected and must not cause infinite loops. When a cycle is encountered,
    the path is stopped at the first repetition of a tenant.

12. Hop roles:
    - For each hop, determine the candidate roles as follows:
      - Compute the effective roles for (target_tenant, user) at the SAML
        assertion time.
      - Intersect that set with the roles listed in the SAML assertion.
    - If the intersection is non-empty, you may choose any role_name from
      that intersection to represent the hop.
    - If the intersection is empty (for example, if the SAML assertion
      carries roles that are not actually effective for the user at that
      time), role_name for that hop must be the empty string "".
    - Subsequent logic that inspects role_name (e.g., admin detection,
      trusted_role_only) uses these post-intersection values only.

Risk scoring:

13. The meta-policies file at /app/logs/meta_policies.json contains:

    - trusted_roles: array of role names considered benign.
    - high_value_tenants: array of canonical tenant IDs.
    - risk_weights: an object with weights:
      bad_asn, noncompliant_device, known_bad_ip,
      cross_tenant_hop, admin_role, high_value_target.
    - corp_asns: array of integers.
    - lateral_drift_window_minutes: integer.

14. For each hop in a corridor, compute a per-hop risk contribution:

    - Start with 0.
    - Add risk_weights.cross_tenant_hop for every hop (all hops are cross-
      tenant in this task).
    - Add risk_weights.admin_role if the lowercased role_name contains any
      of the substrings "admin", "owner", or "root".
    - Join IP information by matching canonicalized idp_auth.ip against
      ip_geo_asn.ip_canonical. If no match, ASN may be null and no ASN-based
      weights apply.
    - bad_asn:
      - If asn is not null and asn is not in corp_asns, add
        risk_weights.bad_asn.
    - known_bad_ip:
      - If is_known_bad is true, add risk_weights.known_bad_ip.
    - noncompliant_device:
      - If device.compliance_state == "noncompliant", add
        risk_weights.noncompliant_device.

15. Corridor total risk is the sum of all per-hop contributions. If the
    target tenant is in high_value_tenants, add
    risk_weights.high_value_target once for the corridor.

Drift computation:

16. For each corridor, define a drift window as the
    lateral_drift_window_minutes immediately preceding the corridor's
    last_seen_ts (the latest ts of any associated session_activity).

17. Partition that window into two equal halves:

    - early half and late half.
    - risk_before is the sum of per-hop contributions for events whose
      ts falls into the early half.
    - risk_after is the sum of per-hop contributions for events whose ts
      falls into the late half.
    - If an event falls outside the drift window, it does not contribute to
      risk_before or risk_after, but may still contribute to the overall
      risk_score.

18. A corridor is drifted=true if and only if risk_after > risk_before.

Flags and stats:

19. trusted_role_only:

    - For a corridor, collect all non-empty role_name values from its hops.
    - If this set is non-empty and every role_name in it is present in
      trusted_roles, then trusted_role_only must be true; otherwise false.

20. involves_high_value_tenant:

    - True if the corridor's target_tenant is in high_value_tenants;
      otherwise false.

21. invalid_rows:
    - For each input file under /app/logs, maintain a counter of skipped
      rows due to malformed timestamps, invalid IPs, or missing required
      fields.
    - The invalid_rows object in global_stats must contain a key for every
      input file name (using the filename only, without directory) with an
      integer count (0 is allowed).

Outputs:

- /app/output/lateral_corridors.json

  - JSON object with:
    - corridors: array
    - global_stats: object
  - corridors[] schema:
    - user_id: string (canonical)
    - origin_tenant: string (canonical)
    - target_tenant: string (canonical)
    - hop_count: integer
    - risk_score_before: number
    - risk_score_after: number
    - drifted: boolean
    - involves_high_value_tenant: boolean
    - trusted_role_only: boolean
    - first_seen_ts: string (ISO8601)
    - last_seen_ts: string (ISO8601)
    - hops: array of objects with:
      - from_tenant: string
      - to_tenant: string
      - trust_type: string
      - role_name: string
      - resource_id: string or null
      - ip_canonical: string or null
      - asn: integer or null
      - device_id: string or null
  - global_stats:
    - total_corridors: integer
    - total_drifted_corridors: integer
    - corridors_into_high_value_tenants: integer
    - top_target_tenants: array of objects:
      - tenant_id: string
      - corridor_count: integer
      - drifted_corridor_count: integer
    - invalid_rows: object mapping each input file name (base name only) to
      an integer count.
  - Ordering:
    - corridors must be sorted in descending order of risk_score_after.
      Ties are broken by:
      1. descending hop_count,
      2. ascending target_tenant (lexicographic),
      3. ascending user_id,
      4. ascending first_seen_ts.
    - top_target_tenants must be sorted in descending corridor_count,
      breaking ties by descending drifted_corridor_count, then ascending
      tenant_id.
  - CRITICAL: This file must be UTF-8 encoded and must end with a single
    newline character ('\n').

- /app/output/summary.txt

  - Strict format:
    Line 1: Shadow Tenant Lateral Drift Summary
    Line 2: ===================================
    Line 3: Total corridors: <int>
    Line 4: Drifted corridors: <int>
    Line 5: High-value target corridors: <int>
    Line 6: Top target tenants:
    Line 7+: One line per top_target_tenants entry in the exact order from
    global_stats.top_target_tenants:
    <tenant_id>: total=<int>, drifted=<int>
    Final line: Invalid rows: <filename>=<int>,<filename>=<int>,...
    - File names must be sorted lexicographically ascending in this line.
  - The file must be UTF-8 encoded and must end with a single '\n'.

- /app/output/tenant_index.csv
  - CSV with header:
    tenant_id,is_high_value,incoming_corridors,incoming_drifted_corridors
  - Each row corresponds to one canonical tenant_id that appears as a
    target_tenant in any corridor.
  - is_high_value is "true" or "false".
  - incoming_corridors and incoming_drifted_corridors must match the values
    implied by corridors and global_stats.
  - tenant_index.csv rows must be sorted ascending by tenant_id.
  - The file must be UTF-8 encoded and must end with a single '\n'.

Your solution must:

- Respect all canonicalization, temporal, corridor, and scoring rules above.
- Produce deterministic outputs given the provided logs.
- Not modify any inputs.
- Produce UTF-8 text files with a final newline.
