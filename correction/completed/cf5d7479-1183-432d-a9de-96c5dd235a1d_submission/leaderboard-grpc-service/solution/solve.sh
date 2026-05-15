#!/bin/bash

# Step 1: Install required packages
pip install grpcio==1.73.0 grpcio-tools==1.73.0

# Step 2: Create the proto file
cat > /app/leaderboard.proto << 'EOF'
syntax = "proto3";

service Leaderboard {
    rpc UpdateScore (UpdateScoreRequest) returns (UpdateScoreResponse) {}
    rpc GetRank (GetRankRequest) returns (GetRankResponse) {}
    rpc GetTopN (TopNRequest) returns (TopNResponse) {}
    rpc GetRange (RangeRequest) returns (RangeResponse) {}
    rpc BatchUpdateScores (BatchUpdateScoresRequest) returns (BatchUpdateScoresResponse) {}
    rpc GetStatistics (StatisticsRequest) returns (StatisticsResponse) {}
    rpc GetScoreHistory (ScoreHistoryRequest) returns (ScoreHistoryResponse) {}
    rpc GetUsersAroundRank (UsersAroundRankRequest) returns (UsersAroundRankResponse) {}
}

message UpdateScoreRequest {
    string board_name = 1;
    string user_id = 2;
    int64 score = 3;
}

message UpdateScoreResponse {
    int32 rank = 1;
    int64 previous_score = 2;
}

message GetRankRequest {
    string board_name = 1;
    string user_id = 2;
}

message GetRankResponse {
    int32 rank = 1;
    int64 score = 2;
    float percentile = 3;
}

message TopNRequest {
    string board_name = 1;
    int32 count = 2;
}

message TopNResponse {
    repeated LeaderboardEntry entries = 1;
}

message RangeRequest {
    string board_name = 1;
    int32 start_rank = 2;
    int32 end_rank = 3;
}

message RangeResponse {
    repeated LeaderboardEntry entries = 1;
}

message LeaderboardEntry {
    string user_id = 1;
    int64 score = 2;
    int32 rank = 3;
}

message ScoreUpdate {
    string user_id = 1;
    int64 score = 2;
}

message BatchUpdateScoresRequest {
    string board_name = 1;
    repeated ScoreUpdate updates = 2;
}

message BatchUpdateResult {
    string user_id = 1;
    int32 rank = 2;
    int64 previous_score = 3;
    bool success = 4;
}

message BatchUpdateScoresResponse {
    int32 updated_count = 1;
    repeated BatchUpdateResult results = 2;
}

message StatisticsRequest {
    string board_name = 1;
}

message StatisticsResponse {
    int32 total_users = 1;
    float average_score = 2;
    float median_score = 3;
    int64 min_score = 4;
    int64 max_score = 5;
    float score_stddev = 6;
}

message ScoreHistoryRequest {
    string board_name = 1;
    string user_id = 2;
    int32 limit = 3;
}

message ScoreHistoryEntry {
    int64 score = 1;
    int32 rank = 2;
    int64 timestamp = 3;
}

message ScoreHistoryResponse {
    string user_id = 1;
    repeated ScoreHistoryEntry entries = 2;
}

message UsersAroundRankRequest {
    string board_name = 1;
    string user_id = 2;
    int32 context_count = 3;
}

message UsersAroundRankResponse {
    LeaderboardEntry target_user = 1;
    repeated LeaderboardEntry above = 2;
    repeated LeaderboardEntry below = 3;
}
EOF

# Step 3: Generate Python code from proto file
cd /app
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. leaderboard.proto

# Step 4: Create the server implementation
cat > /app/server.py << 'EOF'
import grpc
import threading
import time
import math
from concurrent import futures
import leaderboard_pb2
import leaderboard_pb2_grpc


class BoardData:
    def __init__(self):
        self.users = {}  # user_id -> score
        self.history = {}  # user_id -> list of (score, rank, timestamp)
        self.lock = threading.Lock()


class Server(leaderboard_pb2_grpc.LeaderboardServicer):
    def __init__(self):
        super().__init__()
        self.boards = {}
        self.global_lock = threading.Lock()

    def _get_board(self, board_name):
        with self.global_lock:
            if board_name not in self.boards:
                self.boards[board_name] = BoardData()
            return self.boards[board_name]

    def _compute_rankings(self, board):
        """Compute dense rankings for all users in the board."""
        if not board.users:
            return {}
        
        # Sort by score descending, then by user_id ascending for ties
        sorted_users = sorted(board.users.items(), key=lambda x: (-x[1], x[0]))
        
        rankings = {}
        current_rank = 1
        prev_score = None
        
        for user_id, score in sorted_users:
            if prev_score is not None and score != prev_score:
                current_rank += 1
            rankings[user_id] = current_rank
            prev_score = score
        
        return rankings

    def _calculate_percentile(self, board, user_score):
        """Calculate percentile as (users with lower scores / total users) * 100."""
        if not board.users:
            return 0.0
        
        total_users = len(board.users)
        users_below = sum(1 for score in board.users.values() if score < user_score)
        percentile = (users_below / total_users) * 100
        return round(percentile, 2)
    
    def _record_history(self, board, user_id, score, rank):
        """Record score change in history."""
        if user_id not in board.history:
            board.history[user_id] = []
        board.history[user_id].append((score, rank, int(time.time())))
        # Keep only last 100 entries
        if len(board.history[user_id]) > 100:
            board.history[user_id] = board.history[user_id][-100:]

    def UpdateScore(self, request, context):
        # Validate input
        if not request.board_name or not request.user_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name and user_id cannot be empty")
            return leaderboard_pb2.UpdateScoreResponse()
        
        if request.score < 0:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("score cannot be negative")
            return leaderboard_pb2.UpdateScoreResponse()
        
        board = self._get_board(request.board_name)
        
        with board.lock:
            previous_score = board.users.get(request.user_id, 0)
            board.users[request.user_id] = request.score
            rankings = self._compute_rankings(board)
            new_rank = rankings[request.user_id]
            self._record_history(board, request.user_id, request.score, new_rank)
            
            return leaderboard_pb2.UpdateScoreResponse(
                rank=new_rank,
                previous_score=previous_score
            )

    def GetRank(self, request, context):
        # Validate input
        if not request.board_name or not request.user_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name and user_id cannot be empty")
            return leaderboard_pb2.GetRankResponse()

        board = self._get_board(request.board_name)
        
        with board.lock:
            if request.user_id not in board.users:
                return leaderboard_pb2.GetRankResponse(
                    rank=0,
                    score=0,
                    percentile=0.0
                )
            
            score = board.users[request.user_id]
            rankings = self._compute_rankings(board)
            rank = rankings[request.user_id]
            percentile = self._calculate_percentile(board, score)
            
            return leaderboard_pb2.GetRankResponse(
                rank=rank,
                score=score,
                percentile=percentile
            )

    def GetTopN(self, request, context):
        # Validate input
        if not request.board_name:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name cannot be empty")
            return leaderboard_pb2.TopNResponse()

        board = self._get_board(request.board_name)
        
        with board.lock:
            rankings = self._compute_rankings(board)
            # Sort by rank, then by user_id for consistent ordering
            sorted_entries = sorted(
                [(uid, board.users[uid], rankings[uid]) for uid in board.users],
                key=lambda x: (x[2], x[0])  # rank, then user_id
            )
            
            entries = []
            for user_id, score, rank in sorted_entries[:request.count]:
                entries.append(leaderboard_pb2.LeaderboardEntry(
                    user_id=user_id,
                    score=score,
                    rank=rank
                ))
            
            return leaderboard_pb2.TopNResponse(entries=entries)

    def GetRange(self, request, context):
        # Validate input
        if not request.board_name:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name cannot be empty")
            return leaderboard_pb2.RangeResponse()

        if request.start_rank < 1 or request.end_rank < 1:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("rank bounds must be >= 1")
            return leaderboard_pb2.RangeResponse()

        board = self._get_board(request.board_name)
        
        with board.lock:
            if request.start_rank > request.end_rank:
                return leaderboard_pb2.RangeResponse(entries=[])
            
            rankings = self._compute_rankings(board)
            # Sort by rank, then by user_id for consistent ordering
            sorted_entries = sorted(
                [(uid, board.users[uid], rankings[uid]) for uid in board.users],
                key=lambda x: (x[2], x[0])  # rank, then user_id
            )
            
            entries = []
            for user_id, score, rank in sorted_entries:
                if request.start_rank <= rank <= request.end_rank:
                    entries.append(leaderboard_pb2.LeaderboardEntry(
                        user_id=user_id,
                        score=score,
                        rank=rank
                    ))
            
            return leaderboard_pb2.RangeResponse(entries=entries)
    
    def BatchUpdateScores(self, request, context):
        # Validate input
        if not request.board_name:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name cannot be empty")
            return leaderboard_pb2.BatchUpdateScoresResponse()
        
        # Validate all updates first
        for update in request.updates:
            if not update.user_id or update.score < 0:
                context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
                context.set_details(f"Invalid update: user_id={update.user_id}, score={update.score}")
                return leaderboard_pb2.BatchUpdateScoresResponse()
        
        board = self._get_board(request.board_name)
        
        with board.lock:
            results = []
            previous_scores = {}
            
            # Store previous scores
            for update in request.updates:
                previous_scores[update.user_id] = board.users.get(update.user_id, 0)
            
            # Apply all updates
            for update in request.updates:
                board.users[update.user_id] = update.score
            
            # Recalculate rankings
            rankings = self._compute_rankings(board)
            
            # Record history and build results
            for update in request.updates:
                new_rank = rankings[update.user_id]
                self._record_history(board, update.user_id, update.score, new_rank)
                results.append(leaderboard_pb2.BatchUpdateResult(
                    user_id=update.user_id,
                    rank=new_rank,
                    previous_score=previous_scores[update.user_id],
                    success=True
                ))
            
            return leaderboard_pb2.BatchUpdateScoresResponse(
                updated_count=len(results),
                results=results
            )
    
    def GetStatistics(self, request, context):
        # Validate input
        if not request.board_name:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name cannot be empty")
            return leaderboard_pb2.StatisticsResponse()

        board = self._get_board(request.board_name)
        
        with board.lock:
            if not board.users:
                return leaderboard_pb2.StatisticsResponse(
                    total_users=0,
                    average_score=0.0,
                    median_score=0.0,
                    min_score=0,
                    max_score=0,
                    score_stddev=0.0
                )
            
            scores = list(board.users.values())
            total_users = len(scores)
            average_score = sum(scores) / total_users
            min_score = min(scores)
            max_score = max(scores)
            
            # Calculate median
            sorted_scores = sorted(scores)
            if total_users % 2 == 0:
                median_score = (sorted_scores[total_users // 2 - 1] + sorted_scores[total_users // 2]) / 2.0
            else:
                median_score = float(sorted_scores[total_users // 2])
            
            # Calculate standard deviation
            if total_users < 2:
                score_stddev = 0.0
            else:
                variance = sum((x - average_score) ** 2 for x in scores) / total_users
                score_stddev = math.sqrt(variance)
            
            return leaderboard_pb2.StatisticsResponse(
                total_users=total_users,
                average_score=round(average_score, 2),
                median_score=round(median_score, 2),
                min_score=min_score,
                max_score=max_score,
                score_stddev=round(score_stddev, 2)
            )
    
    def GetScoreHistory(self, request, context):
        # Validate input
        if not request.board_name or not request.user_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name and user_id cannot be empty")
            return leaderboard_pb2.ScoreHistoryResponse()

        if request.limit > 100:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("limit cannot exceed 100")
            return leaderboard_pb2.ScoreHistoryResponse()
        
        board = self._get_board(request.board_name)
        
        with board.lock:
            if request.user_id not in board.history:
                return leaderboard_pb2.ScoreHistoryResponse(
                    user_id=request.user_id,
                    entries=[]
                )
            
            history_list = board.history[request.user_id]
            limit = min(request.limit, len(history_list))
            # Most recent first (reverse order)
            recent_history = history_list[-limit:][::-1]
            
            entries = []
            for score, rank, timestamp in recent_history:
                entries.append(leaderboard_pb2.ScoreHistoryEntry(
                    score=score,
                    rank=rank,
                    timestamp=timestamp
                ))
            
            return leaderboard_pb2.ScoreHistoryResponse(
                user_id=request.user_id,
                entries=entries
            )
    
    def GetUsersAroundRank(self, request, context):
        # Validate input
        if not request.board_name or not request.user_id:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("board_name and user_id cannot be empty")
            return leaderboard_pb2.UsersAroundRankResponse()

        if request.context_count > 10:
            context.set_code(grpc.StatusCode.INVALID_ARGUMENT)
            context.set_details("context_count cannot exceed 10")
            return leaderboard_pb2.UsersAroundRankResponse()
        
        board = self._get_board(request.board_name)
        
        with board.lock:
            if request.user_id not in board.users:
                return leaderboard_pb2.UsersAroundRankResponse(
                    target_user=leaderboard_pb2.LeaderboardEntry(
                        user_id=request.user_id,
                        score=0,
                        rank=0
                    ),
                    above=[],
                    below=[]
                )
            
            rankings = self._compute_rankings(board)
            target_rank = rankings[request.user_id]
            target_score = board.users[request.user_id]
            
            # Build sorted list of all entries
            sorted_entries = sorted(
                [(uid, board.users[uid], rankings[uid]) for uid in board.users],
                key=lambda x: (x[2], x[0])  # rank, then user_id
            )
            
            # Find target position
            target_idx = next(i for i, (uid, _, _) in enumerate(sorted_entries) if uid == request.user_id)
            
            # Get users above (better ranks)
            above = []
            context_count = min(request.context_count, len(sorted_entries))
            for i in range(max(0, target_idx - context_count), target_idx):
                uid, score, rank = sorted_entries[i]
                above.append(leaderboard_pb2.LeaderboardEntry(
                    user_id=uid,
                    score=score,
                    rank=rank
                ))
            
            # Get users below (worse ranks)
            below = []
            for i in range(target_idx + 1, min(len(sorted_entries), target_idx + 1 + context_count)):
                uid, score, rank = sorted_entries[i]
                below.append(leaderboard_pb2.LeaderboardEntry(
                    user_id=uid,
                    score=score,
                    rank=rank
                ))
            
            return leaderboard_pb2.UsersAroundRankResponse(
                target_user=leaderboard_pb2.LeaderboardEntry(
                    user_id=request.user_id,
                    score=target_score,
                    rank=target_rank
                ),
                above=above,
                below=below
            )


if __name__ == '__main__':
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    leaderboard_pb2_grpc.add_LeaderboardServicer_to_server(Server(), server)
    server.add_insecure_port('[::]:5328')
    server.start()
    server.wait_for_termination()
EOF

# Step 5: Run the server in the background
cd /app
setsid python server.py >/dev/null 2>&1 &

# Wait for server to start
sleep 2
