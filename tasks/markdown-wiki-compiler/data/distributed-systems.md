---
title: Distributed Systems
author: John Doe
tags: [distributed-systems, computer-science]
---

# Distributed Systems Overview and Core Concepts

A distributed system is a collection of independent computers that appears to its users as a single coherent system.

## Key Concepts

### Consistency

Distributed systems must handle consistency across multiple nodes. See [[consensus]] for algorithms
that help achieve this.

### Availability

High availability is crucial for distributed systems. This often conflicts with consistency,
as described in the CAP theorem.

### Partition Tolerance

Systems must continue to operate despite network partitions.

## Common Patterns

{{include:patterns.md}}

## Related Topics

- [[consensus|Consensus Algorithms]]
- [[databases|Database Systems]]
- [[replication|Replication Strategies]]

![Distributed System Architecture](images/distributed-arch.png)

