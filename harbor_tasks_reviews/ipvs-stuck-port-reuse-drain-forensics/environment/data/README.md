# Forensic snapshot from LVS_NODE_01

The bundle was captured immediately after the 14:00 rolling deploy. Files
group by source:

- `ipvsadm_t0.txt`, `ipvsadm_t30.txt`, `ipvsadm_t60.txt` — three timestamped
  IPVS connection-table dumps (`ipvsadm -L -n -c`) at 14:00:00, 14:00:30, and
  14:01:00.
- `capture.pcap` — packet capture on the LVS node's client-facing interface
  for the same minute.
- `sysctls.txt` — kernel sysctls dump from the LVS node.
- `endpoint_log.txt` — kube-proxy endpoint update log around the deploy.
- `cluster/` — relevant Kubernetes manifests (Service, EndpointSlice,
  Deployment) and worker/pod state.
- `network/` — supporting Linux network state (iptables-save, conntrack
  stats, netstat, route, ipvsadm aggregate stats).
- `kubelet/` — kubelet log and pod event stream around the deploy.
- `lvs/` — keepalived config and per-real-server health snapshot.

Treat everything as read-only evidence captured at the snapshot times above.
