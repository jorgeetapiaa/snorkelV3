# Leaderboard gRPC Service

Build a gRPC-based leaderboard service that supports multiple game leaderboards, score updates, ranking queries, and percentile calculations.

## Requirements

### 1. Install Required Packages
Install the following Python packages system-wide using pip:
- grpcio (version 1.73.0)
- grpcio-tools (version 1.73.0)

### 2. Create Protocol Buffer Definition
Create a file `/app/leaderboard.proto` containing:

**Package**: Use `syntax = "proto3";` at the top of the file.

**Service Definition**: Define a service called `Leaderboard` with the following RPCs:

1. **UpdateScore** RPC:
   - Request message: `UpdateScoreRequest`
     - `board_name` (string): Name of the leaderboard
     - `user_id` (string): User identifier
     - `score` (int64): New score value
   - Response message: `UpdateScoreResponse`
     - `rank` (int32): User's new rank on the leaderboard (1-indexed)
     - `previous_score` (int64): User's previous score (0 if new user)

2. **GetRank** RPC:
   - Request message: `GetRankRequest`
     - `board_name` (string): Name of the leaderboard
     - `user_id` (string): User identifier
   - Response message: `GetRankResponse`
     - `rank` (int32): User's rank (0 if user not found)
     - `score` (int64): User's score (0 if user not found)
     - `percentile` (float): Percentage of users with lower scores (0.0 to 100.0, 0.0 if user not found)

3. **GetTopN** RPC:
   - Request message: `TopNRequest`
     - `board_name` (string): Name of the leaderboard
     - `count` (int32): Number of top entries to return
   - Response message: `TopNResponse`
     - `entries` (repeated LeaderboardEntry): List of top entries

4. **GetRange** RPC:
   - Request message: `RangeRequest`
     - `board_name` (string): Name of the leaderboard
     - `start_rank` (int32): Starting rank (1-indexed, inclusive)
     - `end_rank` (int32): Ending rank (1-indexed, inclusive)
   - Response message: `RangeResponse`
     - `entries` (repeated LeaderboardEntry): List of entries in range

**LeaderboardEntry Message**:
- `user_id` (string): User identifier
- `score` (int64): User's score
- `rank` (int32): User's rank (1-indexed)

### 3. Generate Python Code
Generate the Python protobuf and gRPC code from `/app/leaderboard.proto`:
- Run the protoc compiler with grpc_tools to generate `leaderboard_pb2.py` and `leaderboard_pb2_grpc.py`
- Place both generated files in the `/app` directory

### 4. Implement the Server
Create `/app/server.py` implementing the `Leaderboard` service with the following behavior:

**Server Class**: Define a class called `Server` that implements the `LeaderboardServicer`.

**Dense Ranking**: Use dense ranking where ties get the same rank and the next rank follows immediately. For example, if two users tie for rank 1, the next user gets rank 2 (not rank 3).

**Score Ordering**: Higher scores get better (lower) ranks. Rank 1 is the best.

**Ties**: When users have the same score, they share the same rank. Among tied users for ordering purposes (e.g., in GetTopN), order by user_id alphabetically (ascending).

**Percentile Calculation**: Calculate as (number of users with strictly lower scores / total number of users) * 100. Round to 2 decimal places.

**UpdateScore Behavior**:
- If the user exists, update their score and return the previous score
- If the user is new, add them and return previous_score as 0
- Return the user's new rank after the update

**GetRank Behavior**:
- Return rank=0, score=0, percentile=0.0 if user not found
- Otherwise return the user's current rank, score, and percentile

**GetTopN Behavior**:
- Return up to `count` entries starting from rank 1
- If fewer entries exist, return all of them
- Entries are ordered by rank (ascending)

**GetRange Behavior**:
- Return entries where rank >= start_rank AND rank <= end_rank
- If a rank range is invalid (start > end), return empty list
- Entries are ordered by rank (ascending)

**Board Independence**: Each named leaderboard operates independently.

### 5. Additional RPCs (REQUIRED)

5. **BatchUpdateScores** RPC:
   - Request message: `BatchUpdateScoresRequest`
     - `board_name` (string): Name of the leaderboard
     - `updates` (repeated ScoreUpdate): List of score updates
   - Response message: `BatchUpdateScoresResponse`
     - `updated_count` (int32): Number of successfully updated users
     - `results` (repeated BatchUpdateResult): Results for each update
   
   **ScoreUpdate Message**:
   - `user_id` (string): User identifier
   - `score` (int64): New score value
   
   **BatchUpdateResult Message**:
   - `user_id` (string): User identifier
   - `rank` (int32): User's new rank
   - `previous_score` (int64): Previous score (0 if new user)
   - `success` (bool): Whether update succeeded
   
   **Behavior**:
   - Process all updates atomically (all succeed or all fail)
   - If any update is invalid (negative score, empty user_id), reject entire batch and return error status
   - Return results in the same order as input
   - Update all scores first, then recalculate all rankings once for the entire batch

6. **GetStatistics** RPC:
   - Request message: `StatisticsRequest`
     - `board_name` (string): Name of the leaderboard
   - Response message: `StatisticsResponse`
     - `total_users` (int32): Total number of users
     - `average_score` (float): Average score (0.0 if no users)
     - `median_score` (float): Median score (0.0 if no users)
     - `min_score` (int64): Minimum score (0 if no users)
     - `max_score` (int64): Maximum score (0 if no users)
     - `score_stddev` (float): Standard deviation of scores (0.0 if < 2 users)
   
   **Behavior**:
   - Calculate statistics from current leaderboard state
   - Round all float values to 2 decimal places
   - Median: middle value when sorted (average of two middle values if even count)

7. **GetScoreHistory** RPC:
   - Request message: `ScoreHistoryRequest`
     - `board_name` (string): Name of the leaderboard
     - `user_id` (string): User identifier
     - `limit` (int32): Maximum number of history entries to return (max 100)
   - Response message: `ScoreHistoryResponse`
     - `user_id` (string): User identifier
     - `entries` (repeated ScoreHistoryEntry): History entries (most recent first)
   
   **ScoreHistoryEntry Message**:
   - `score` (int64): Score value
   - `rank` (int32): Rank at time of score
   - `timestamp` (int64): Unix timestamp (seconds since epoch)
   
   **Behavior**:
   - Track score changes for each user
   - Return up to `limit` most recent entries (max 100)
   - If user not found, return empty entries list
   - Entries ordered by timestamp descending (most recent first)

8. **GetUsersAroundRank** RPC:
   - Request message: `UsersAroundRankRequest`
     - `board_name` (string): Name of the leaderboard
     - `user_id` (string): User identifier
     - `context_count` (int32): Number of users above and below to include (max 10)
   - Response message: `UsersAroundRankResponse`
     - `target_user` (LeaderboardEntry): The requested user
     - `above` (repeated LeaderboardEntry): Users with better ranks (ordered by rank ascending)
     - `below` (repeated LeaderboardEntry): Users with worse ranks (ordered by rank ascending)
   
   **Behavior**:
   - Return the target user plus `context_count` users above and below
   - If user not found, return empty response (target_user with rank=0)
   - Limit `context_count` to maximum 10
   - If fewer users exist above/below, return all available

### 6. Run the Server
Start the gRPC server listening on port `5328` and keep it running in the background.

## Additional Requirements

**Score History Tracking**: The server must track all score changes for each user. When UpdateScore or BatchUpdateScores is called, record the timestamp, score, and rank at that moment.

**Thread Safety**: All operations must be thread-safe. Use appropriate locking mechanisms to prevent race conditions when multiple clients access the same leaderboard concurrently.

**Input Validation**:
- Reject negative scores (return error status)
- Reject empty board_name or user_id (return error status)
- Reject invalid rank ranges (start_rank < 1 or end_rank < 1)
- Reject limit > 100 in GetScoreHistory
- Reject context_count > 10 in GetUsersAroundRank

**Error Handling**: Use gRPC status codes appropriately:
- `INVALID_ARGUMENT` for invalid input parameters
- `NOT_FOUND` for non-existent boards (optional, can return empty results)
- `INTERNAL` for unexpected errors

## Expected Files After Completion
- `/app/leaderboard.proto` - Protocol buffer definition
- `/app/leaderboard_pb2.py` - Generated protobuf code
- `/app/leaderboard_pb2_grpc.py` - Generated gRPC code
- `/app/server.py` - Server implementation
