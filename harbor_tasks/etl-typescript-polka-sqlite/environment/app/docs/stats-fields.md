# /api/__stats fields

Counters mirror the legacy Flask reference task:

- activities_request_count — hits to /api/activities.
- transient_error_count — injected 503 responses in transient_once mode.
- page_2_request_count — requests whose resolved page is 2.
- timeout_injected_count — first-hit delays in timeout_once mode.
- malformed_json_count — malformed JSON injections in malformed_json_once mode.
