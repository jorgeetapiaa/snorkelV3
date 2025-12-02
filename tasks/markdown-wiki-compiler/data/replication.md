## Replication Strategies

Replication is the process of maintaining copies of data across multiple nodes.

### Synchronous Replication

All replicas must acknowledge before a write is considered complete.

### Asynchronous Replication

The primary acknowledges immediately, replicas catch up later.

### Semi-Synchronous

A hybrid approach where at least one replica must acknowledge.

![Replication Diagram](images/test-image.jpg)

For consensus-based replication, see [[consensus]].

