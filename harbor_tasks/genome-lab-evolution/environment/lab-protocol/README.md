# Lab controller stream protocol

The lab controller protocol is a synchronous JSON Lines exchange over standard input and standard output. A controller process starts once for a culture program and remains alive for all 18 generations. The lab writes one observation line, flushes it, and reads one action line before changing the culture. There is no opening handshake, command-line argument, HTTP transport, seed, program identifier, or look-ahead message.

Each line is one UTF-8 JSON object followed by a newline. Observation objects follow observation.schema.json and action objects follow action.schema.json. The action turn_id echoes the observation turn_id. Standard output is reserved for action lines, while diagnostic output belongs on standard error.

The lab validates the action before applying it. commitment is bounded by legal.commitment_max. An edit is legal when its listed cost is no greater than stores.evidence. A legal edit raises that adaptation by one level before the current assay is resolved and deducts the listed evidence cost. Only one edit can be made in a generation.

After the eighteenth action has been consumed, or immediately after culture collapse, the lab closes the controller's standard input. A conforming controller reaches end of file, closes normally, and emits no trailing summary.
