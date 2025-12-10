## Lab Context
- Device code TTL is set to 1200 seconds (20 minutes) for legacy TV and IoT clients; user codes remain valid for that entire window.
- Polling interval should be 5 seconds for consumer clients and 10 seconds for IoT. Anything faster risks lockouts; anything slower delays detection.
- Some edge devices buffer user_code and device_code in logs, making replay possible if codes are stolen before the TTL expires.

## Investigation Goal
- Identify any device_code reuse from new networks, especially after the expected expiration window.
- Flag token grants that occur without a matching user_verification step.
- Highlight codes polled from multiple source IPs while still in `authorization_pending` to catch attacker replays in the slow-rotation environment.
