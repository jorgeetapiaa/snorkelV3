Our service mesh p95 jumped from 50ms to about 4 seconds right after a rolling deploy at 14:00 today. Some traffic is stuck on pods we just terminated; a chunk is also draining naturally.

All data is in /app/data: IPVS connection-table snapshots at 14:00:00, 14:00:30, and 14:01:00 in ipvsadm_t0.txt, ipvsadm_t30.txt, and ipvsadm_t60.txt, kernel sysctls in sysctls.txt, endpoint-update log in endpoint_log.txt, and a packet capture in capture.pcap.

Use ipvsadm_t0.txt and ipvsadm_t30.txt to classify stuck flows; ipvsadm_t60.txt is for context only. A flow to a terminating backend is stuck if present in both snapshots with its IPVS timer decreased by less than 25 seconds over the 30-second interval, meaning new traffic refreshed the entry. Stuck ESTABLISHED flows are hard_stuck; TIME_WAIT are soft_stuck.

Tell me the total stuck-flow count split into hard_stuck and soft_stuck, and the latest packet from the client toward the virtual IP that matches any stuck flow's source-port and virtual-port pair, expressed as integer seconds elapsed from the first snapshot's wall-clock time.

Write JSON to /app/output/answer.json. The four keys must all be integers and named stuck_flows, hard_stuck, soft_stuck, and latest_refresh_packet_seconds. hard_stuck plus soft_stuck must equal stuck_flows.
