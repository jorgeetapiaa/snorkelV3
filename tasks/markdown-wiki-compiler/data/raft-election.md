### Raft Leader Election Process

1. **Follower State**: All nodes start as followers
2. **Timeout**: If a follower doesn't hear from a leader, it becomes a candidate
3. **Request Votes**: The candidate requests votes from other nodes
4. **Majority**: If it receives votes from a majority, it becomes the leader
5. **Heartbeats**: The leader sends periodic heartbeats to maintain authority

