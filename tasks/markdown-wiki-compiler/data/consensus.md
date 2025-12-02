---
title: Consensus Algorithms
author: Jane Smith
tags: [consensus, paxos, raft, algorithms]
---

# Consensus Algorithms for Distributed Systems

Consensus algorithms allow multiple nodes in a distributed system to agree on a single value,
even in the presence of failures.

## Paxos

Paxos is a family of protocols for solving consensus in a network of unreliable processors.
It was first described by Leslie Lamport in 1998.

### Key Properties

- Safety: Only a single value is chosen
- Liveness: Some proposed value is eventually chosen
- Fault tolerance: Can tolerate f failures with 2f+1 nodes

## Raft

Raft is a consensus algorithm designed to be more understandable than Paxos while providing
the same guarantees.

### Leader Election

{{include:raft-election.md}}

### Log Replication

Raft uses a strong leader approach where all log entries flow from the leader to followers.

![Raft State Machine](images/raft-states.png)

## Comparison

Both Paxos and Raft achieve consensus, but Raft is generally considered easier to understand
and implement. See [[distributed-systems]] for more context.

## References

For more on distributed systems, see the [[distributed-systems|main overview]].

