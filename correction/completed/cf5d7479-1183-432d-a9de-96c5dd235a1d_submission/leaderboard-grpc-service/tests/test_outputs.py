"""
Tests for the Leaderboard gRPC Service task.
Tests verify proto file creation, code generation, server implementation,
ranking logic, and percentile calculations.
"""

import socket
import sys
from pathlib import Path

# Add /app to path for importing generated modules
sys.path.insert(0, "/app")


def _assert_invalid_argument(call):
    """Assert a gRPC call is rejected with INVALID_ARGUMENT."""
    import grpc
    import pytest

    with pytest.raises(grpc.RpcError) as exc_info:
        call()
    assert exc_info.value.code() == grpc.StatusCode.INVALID_ARGUMENT


def test_proto_file_exists():
    """Verify that the leaderboard.proto file exists at /app/leaderboard.proto."""
    proto_path = Path("/app/leaderboard.proto")
    assert proto_path.exists(), "Proto file /app/leaderboard.proto was not created"


def test_proto_file_contains_service():
    """Verify the proto file defines the Leaderboard service."""
    proto_path = Path("/app/leaderboard.proto")
    content = proto_path.read_text()
    assert "service Leaderboard" in content, "Proto file must define Leaderboard service"


def test_proto_file_contains_update_score_rpc():
    """Verify the proto file defines the UpdateScore RPC."""
    proto_path = Path("/app/leaderboard.proto")
    content = proto_path.read_text()
    assert "rpc UpdateScore" in content, "Proto file must define UpdateScore RPC"
    assert "UpdateScoreRequest" in content, "Proto file must define UpdateScoreRequest"
    assert "UpdateScoreResponse" in content, "Proto file must define UpdateScoreResponse"


def test_proto_file_contains_get_rank_rpc():
    """Verify the proto file defines the GetRank RPC."""
    proto_path = Path("/app/leaderboard.proto")
    content = proto_path.read_text()
    assert "rpc GetRank" in content, "Proto file must define GetRank RPC"
    assert "GetRankRequest" in content, "Proto file must define GetRankRequest"
    assert "GetRankResponse" in content, "Proto file must define GetRankResponse"


def test_proto_file_contains_top_n_rpc():
    """Verify the proto file defines the GetTopN RPC."""
    proto_path = Path("/app/leaderboard.proto")
    content = proto_path.read_text()
    assert "rpc GetTopN" in content, "Proto file must define GetTopN RPC"
    assert "TopNRequest" in content, "Proto file must define TopNRequest"
    assert "TopNResponse" in content, "Proto file must define TopNResponse"


def test_proto_file_contains_range_rpc():
    """Verify the proto file defines the GetRange RPC."""
    proto_path = Path("/app/leaderboard.proto")
    content = proto_path.read_text()
    assert "rpc GetRange" in content, "Proto file must define GetRange RPC"
    assert "RangeRequest" in content, "Proto file must define RangeRequest"
    assert "RangeResponse" in content, "Proto file must define RangeResponse"


def test_proto_file_contains_leaderboard_entry():
    """Verify the proto file defines the LeaderboardEntry message."""
    proto_path = Path("/app/leaderboard.proto")
    content = proto_path.read_text()
    assert "LeaderboardEntry" in content, "Proto file must define LeaderboardEntry"


def test_grpcio_installed():
    """Verify that grpcio package is installed."""
    try:
        import grpc
        assert grpc is not None
    except ImportError:
        assert False, "grpcio package was not installed"


def test_generated_pb2_exists():
    """Verify that leaderboard_pb2.py was generated."""
    pb2_path = Path("/app/leaderboard_pb2.py")
    assert pb2_path.exists(), "Generated file /app/leaderboard_pb2.py does not exist"


def test_generated_pb2_grpc_exists():
    """Verify that leaderboard_pb2_grpc.py was generated."""
    pb2_grpc_path = Path("/app/leaderboard_pb2_grpc.py")
    assert pb2_grpc_path.exists(), "Generated file /app/leaderboard_pb2_grpc.py does not exist"


def test_server_file_exists():
    """Verify that server.py was created at /app/server.py."""
    server_path = Path("/app/server.py")
    assert server_path.exists(), "Server file /app/server.py was not created"


def test_server_contains_server_class():
    """Verify that server.py defines a Server class."""
    server_path = Path("/app/server.py")
    content = server_path.read_text()
    assert "class Server" in content, "server.py must define a Server class"


def test_server_listening_on_port():
    """Anti-cheating: Verify that the gRPC server is listening on port 5328."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(5)
    result = sock.connect_ex(("127.0.0.1", 5328))
    sock.close()
    assert result == 0, "Server is not listening on port 5328"


def test_update_score_new_user():
    """Test UpdateScore for a new user returns previous_score=0."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        response = stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name="test_board_new",
            user_id="user1",
            score=100
        ))
        assert response.previous_score == 0, "New user should have previous_score=0"
        assert response.rank == 1, "First user should have rank=1"
    finally:
        channel.close()


def test_update_score_existing_user():
    """Test UpdateScore for existing user returns previous score."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        # Add user
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name="test_board_existing",
            user_id="user1",
            score=100
        ))
        # Update user
        response = stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name="test_board_existing",
            user_id="user1",
            score=200
        ))
        assert response.previous_score == 100, "Should return previous score"
    finally:
        channel.close()


def test_get_rank_not_found():
    """Test GetRank for non-existent user returns zeros."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        response = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name="test_board_notfound",
            user_id="nonexistent"
        ))
        assert response.rank == 0, "Non-existent user should have rank=0"
        assert response.score == 0, "Non-existent user should have score=0"
        assert response.percentile == 0.0, "Non-existent user should have percentile=0.0"
    finally:
        channel.close()


def test_get_rank_found():
    """Test GetRank for existing user returns correct values."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name="test_board_found",
            user_id="user1",
            score=500
        ))
        response = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name="test_board_found",
            user_id="user1"
        ))
        assert response.rank == 1, "Should have rank=1"
        assert response.score == 500, "Should have score=500"
    finally:
        channel.close()


def test_dense_ranking():
    """Test that dense ranking is used (ties share rank, next rank follows immediately)."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "dense_ranking_test"
        # Add users with scores: 100, 100, 50
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="alice", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="bob", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="charlie", score=50
        ))

        # Both alice and bob should be rank 1 (tied)
        alice = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="alice"
        ))
        bob = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="bob"
        ))
        charlie = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="charlie"
        ))

        assert alice.rank == 1, "Alice (score=100) should be rank 1"
        assert bob.rank == 1, "Bob (score=100) should be rank 1 (tied)"
        assert charlie.rank == 2, "Charlie (score=50) should be rank 2 (dense ranking)"
    finally:
        channel.close()


def test_higher_score_gets_better_rank():
    """Test that higher scores get better (lower) ranks."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "score_order_test"
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="low", score=10
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="high", score=1000
        ))

        low = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="low"
        ))
        high = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="high"
        ))

        assert high.rank < low.rank, "Higher score should get lower (better) rank"
        assert high.rank == 1, "Highest scorer should be rank 1"
    finally:
        channel.close()


def test_percentile_calculation():
    """Test percentile calculation: (users with lower scores / total) * 100."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import pytest

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "percentile_test"
        # Add 4 users with distinct scores: 10, 20, 30, 40
        for user_id, score in [("u1", 10), ("u2", 20), ("u3", 30), ("u4", 40)]:
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name, user_id=user_id, score=score
            ))

        # u1 (score=10): 0 users below -> 0%
        u1 = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u1"
        ))
        assert u1.percentile == pytest.approx(0.0, abs=0.01)

        # u2 (score=20): 1 user below -> 25%
        u2 = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u2"
        ))
        assert u2.percentile == pytest.approx(25.0, abs=0.01)

        # u4 (score=40): 3 users below -> 75%
        u4 = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u4"
        ))
        assert u4.percentile == pytest.approx(75.0, abs=0.01)
    finally:
        channel.close()


def test_get_top_n():
    """Test GetTopN returns top N entries ordered by rank."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "top_n_test"
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="third", score=10
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="first", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="second", score=50
        ))

        response = stub.GetTopN(leaderboard_pb2.TopNRequest(
            board_name=board_name, count=2
        ))

        assert len(response.entries) == 2, "Should return 2 entries"
        assert response.entries[0].user_id == "first", "First entry should be 'first'"
        assert response.entries[0].rank == 1
        assert response.entries[1].user_id == "second", "Second entry should be 'second'"
        assert response.entries[1].rank == 2
    finally:
        channel.close()


def test_get_top_n_fewer_entries():
    """Test GetTopN when requesting more entries than exist."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "top_n_fewer_test"
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="only_user", score=100
        ))

        response = stub.GetTopN(leaderboard_pb2.TopNRequest(
            board_name=board_name, count=10
        ))

        assert len(response.entries) == 1, "Should return only 1 entry (all that exist)"
    finally:
        channel.close()


def test_get_range():
    """Test GetRange returns entries within rank range."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "range_test"
        for user_id, score in [("u1", 100), ("u2", 80), ("u3", 60), ("u4", 40), ("u5", 20)]:
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name, user_id=user_id, score=score
            ))

        # Get ranks 2-4
        response = stub.GetRange(leaderboard_pb2.RangeRequest(
            board_name=board_name, start_rank=2, end_rank=4
        ))

        assert len(response.entries) == 3, f"Should return 3 entries, got {len(response.entries)}"
        ranks = [e.rank for e in response.entries]
        assert ranks == [2, 3, 4], f"Ranks should be [2, 3, 4], got {ranks}"
    finally:
        channel.close()


def test_get_range_invalid():
    """Test GetRange with invalid range (start > end) returns empty."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "range_invalid_test"
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="user1", score=100
        ))

        response = stub.GetRange(leaderboard_pb2.RangeRequest(
            board_name=board_name, start_rank=5, end_rank=2
        ))

        assert len(response.entries) == 0, "Invalid range should return empty list"
    finally:
        channel.close()


def test_board_independence():
    """Test that different boards operate independently."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        # Add same user to different boards with different scores
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name="board_a", user_id="user1", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name="board_b", user_id="user1", score=500
        ))

        rank_a = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name="board_a", user_id="user1"
        ))
        rank_b = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name="board_b", user_id="user1"
        ))

        assert rank_a.score == 100, "Board A should have score=100"
        assert rank_b.score == 500, "Board B should have score=500"
    finally:
        channel.close()


def test_ties_ordered_by_user_id():
    """Test that tied users are ordered alphabetically by user_id in GetTopN."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "ties_order_test"
        # Add users with same score
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="zack", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="alice", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="bob", score=100
        ))

        response = stub.GetTopN(leaderboard_pb2.TopNRequest(
            board_name=board_name, count=3
        ))

        # All have same rank but should be ordered alphabetically
        user_ids = [e.user_id for e in response.entries]
        assert user_ids == ["alice", "bob", "zack"], \
            f"Tied users should be ordered alphabetically, got: {user_ids}"
    finally:
        channel.close()


def test_update_score_rejects_negative_score():
    """Test UpdateScore rejects negative scores with INVALID_ARGUMENT."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        _assert_invalid_argument(lambda: stub.UpdateScore(
            leaderboard_pb2.UpdateScoreRequest(
                board_name="negative_score_validation",
                user_id="user1",
                score=-1,
            )
        ))
    finally:
        channel.close()


def test_empty_identifiers_rejected_across_rpcs():
    """Test RPCs reject empty board_name and user_id fields with INVALID_ARGUMENT."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        _assert_invalid_argument(lambda: stub.UpdateScore(
            leaderboard_pb2.UpdateScoreRequest(board_name="", user_id="user1", score=10)
        ))
        _assert_invalid_argument(lambda: stub.UpdateScore(
            leaderboard_pb2.UpdateScoreRequest(board_name="empty_id_update", user_id="", score=10)
        ))
        _assert_invalid_argument(lambda: stub.GetRank(
            leaderboard_pb2.GetRankRequest(board_name="", user_id="user1")
        ))
        _assert_invalid_argument(lambda: stub.GetRank(
            leaderboard_pb2.GetRankRequest(board_name="empty_id_rank", user_id="")
        ))
        _assert_invalid_argument(lambda: stub.GetTopN(
            leaderboard_pb2.TopNRequest(board_name="", count=1)
        ))
        _assert_invalid_argument(lambda: stub.GetRange(
            leaderboard_pb2.RangeRequest(board_name="", start_rank=1, end_rank=1)
        ))
        _assert_invalid_argument(lambda: stub.BatchUpdateScores(
            leaderboard_pb2.BatchUpdateScoresRequest(
                board_name="empty_id_batch",
                updates=[leaderboard_pb2.ScoreUpdate(user_id="", score=10)],
            )
        ))
        _assert_invalid_argument(lambda: stub.BatchUpdateScores(
            leaderboard_pb2.BatchUpdateScoresRequest(
                board_name="",
                updates=[leaderboard_pb2.ScoreUpdate(user_id="user1", score=10)],
            )
        ))
        _assert_invalid_argument(lambda: stub.GetStatistics(
            leaderboard_pb2.StatisticsRequest(board_name="")
        ))
        _assert_invalid_argument(lambda: stub.GetScoreHistory(
            leaderboard_pb2.ScoreHistoryRequest(board_name="", user_id="user1", limit=1)
        ))
        _assert_invalid_argument(lambda: stub.GetScoreHistory(
            leaderboard_pb2.ScoreHistoryRequest(
                board_name="empty_id_history",
                user_id="",
                limit=1,
            )
        ))
        _assert_invalid_argument(lambda: stub.GetUsersAroundRank(
            leaderboard_pb2.UsersAroundRankRequest(
                board_name="",
                user_id="user1",
                context_count=1,
            )
        ))
        _assert_invalid_argument(lambda: stub.GetUsersAroundRank(
            leaderboard_pb2.UsersAroundRankRequest(
                board_name="empty_id_around",
                user_id="",
                context_count=1,
            )
        ))
    finally:
        channel.close()


def test_get_range_rejects_non_positive_rank_bounds():
    """Test GetRange rejects start_rank or end_rank values below 1."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        _assert_invalid_argument(lambda: stub.GetRange(
            leaderboard_pb2.RangeRequest(
                board_name="range_bound_validation",
                start_rank=0,
                end_rank=2,
            )
        ))
        _assert_invalid_argument(lambda: stub.GetRange(
            leaderboard_pb2.RangeRequest(
                board_name="range_bound_validation",
                start_rank=1,
                end_rank=0,
            )
        ))
    finally:
        channel.close()


def test_get_score_history_rejects_limit_over_100():
    """Test GetScoreHistory rejects limits greater than 100."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        _assert_invalid_argument(lambda: stub.GetScoreHistory(
            leaderboard_pb2.ScoreHistoryRequest(
                board_name="history_limit_validation",
                user_id="user1",
                limit=101,
            )
        ))
    finally:
        channel.close()


def test_get_users_around_rank_rejects_context_over_10():
    """Test GetUsersAroundRank rejects context_count values greater than 10."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        _assert_invalid_argument(lambda: stub.GetUsersAroundRank(
            leaderboard_pb2.UsersAroundRankRequest(
                board_name="around_context_validation",
                user_id="user1",
                context_count=11,
            )
        ))
    finally:
        channel.close()


# ============== Advanced Complexity Tests ==============

def test_batch_update_scores():
    """Test BatchUpdateScores updates multiple users atomically."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "batch_test"
        response = stub.BatchUpdateScores(leaderboard_pb2.BatchUpdateScoresRequest(
            board_name=board_name,
            updates=[
                leaderboard_pb2.ScoreUpdate(user_id="u1", score=100),
                leaderboard_pb2.ScoreUpdate(user_id="u2", score=200),
                leaderboard_pb2.ScoreUpdate(user_id="u3", score=300)
            ]
        ))
        
        assert response.updated_count == 3
        assert len(response.results) == 3
        assert all(r.success for r in response.results)
        
        # Verify rankings
        u1_rank = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u1"
        ))
        assert u1_rank.rank == 3  # Lowest score
    finally:
        channel.close()


def test_batch_update_atomicity():
    """Test that batch updates are atomic (all or nothing)."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "batch_atomic_test"
        # First add a user
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="existing", score=100
        ))
        
        # Try batch with invalid score (negative) - should fail entire batch
        try:
            response = stub.BatchUpdateScores(leaderboard_pb2.BatchUpdateScoresRequest(
                board_name=board_name,
                updates=[
                    leaderboard_pb2.ScoreUpdate(user_id="new1", score=50),
                    leaderboard_pb2.ScoreUpdate(user_id="new2", score=-10)  # Invalid
                ]
            ))
            # If no exception, check that batch failed
            assert not all(r.success for r in response.results), "Batch with invalid score should fail"
        except grpc.RpcError:
            pass  # Expected error
        
        # Verify existing user unchanged
        existing = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="existing"
        ))
        assert existing.score == 100, "Existing user should be unchanged if batch fails"
    finally:
        channel.close()


def test_get_statistics():
    """Test GetStatistics returns correct statistical measures."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import pytest

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "stats_test"
        # Add users with scores: 10, 20, 30, 40, 50
        for i, score in enumerate([10, 20, 30, 40, 50], 1):
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name, user_id=f"u{i}", score=score
            ))
        
        stats = stub.GetStatistics(leaderboard_pb2.StatisticsRequest(
            board_name=board_name
        ))
        
        assert stats.total_users == 5
        assert stats.average_score == pytest.approx(30.0, abs=0.01)
        assert stats.median_score == pytest.approx(30.0, abs=0.01)  # Middle value
        assert stats.min_score == 10
        assert stats.max_score == 50
    finally:
        channel.close()


def test_get_statistics_empty_board():
    """Test GetStatistics for empty board returns zeros."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "stats_empty_test"
        stats = stub.GetStatistics(leaderboard_pb2.StatisticsRequest(
            board_name=board_name
        ))
        
        assert stats.total_users == 0
        assert stats.average_score == 0.0
        assert stats.median_score == 0.0
        assert stats.min_score == 0
        assert stats.max_score == 0
    finally:
        channel.close()


def test_get_score_history():
    """Test GetScoreHistory returns score change history."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import time

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "history_test"
        user_id = "user1"
        
        # Make multiple score updates
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id=user_id, score=100
        ))
        time.sleep(0.1)  # Small delay to ensure different timestamps
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id=user_id, score=200
        ))
        time.sleep(0.1)
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id=user_id, score=300
        ))
        
        history = stub.GetScoreHistory(leaderboard_pb2.ScoreHistoryRequest(
            board_name=board_name, user_id=user_id, limit=10
        ))
        
        assert history.user_id == user_id
        assert len(history.entries) == 3
        # Most recent first
        assert history.entries[0].score == 300
        assert history.entries[1].score == 200
        assert history.entries[2].score == 100
        # Timestamps should be increasing (most recent has highest timestamp)
        assert history.entries[0].timestamp >= history.entries[1].timestamp
    finally:
        channel.close()


def test_get_score_history_limit():
    """Test GetScoreHistory respects limit parameter."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "history_limit_test"
        user_id = "user1"
        
        # Create 5 score updates
        for score in [100, 200, 300, 400, 500]:
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name, user_id=user_id, score=score
            ))
        
        # Request only 3 most recent
        history = stub.GetScoreHistory(leaderboard_pb2.ScoreHistoryRequest(
            board_name=board_name, user_id=user_id, limit=3
        ))
        
        assert len(history.entries) == 3
        assert history.entries[0].score == 500  # Most recent
    finally:
        channel.close()




def test_get_users_around_rank_not_found():
    """Test GetUsersAroundRank for non-existent user."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "around_rank_notfound_test"
        response = stub.GetUsersAroundRank(leaderboard_pb2.UsersAroundRankRequest(
            board_name=board_name, user_id="nonexistent", context_count=5
        ))
        
        assert response.target_user.rank == 0
        assert len(response.above) == 0
        assert len(response.below) == 0
    finally:
        channel.close()


def test_get_users_around_rank_found_user():
    """Test GetUsersAroundRank returns the target user plus nearby ranked users."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "around_rank_found_test"
        for user_id, score in [
            ("u5", 500),
            ("u4", 400),
            ("target", 300),
            ("u2", 200),
            ("u1", 100),
        ]:
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name,
                user_id=user_id,
                score=score,
            ))

        response = stub.GetUsersAroundRank(leaderboard_pb2.UsersAroundRankRequest(
            board_name=board_name,
            user_id="target",
            context_count=2,
        ))

        assert response.target_user.user_id == "target"
        assert response.target_user.score == 300
        assert response.target_user.rank == 3
        assert [entry.user_id for entry in response.above] == ["u5", "u4"]
        assert [entry.rank for entry in response.above] == [1, 2]
        assert [entry.user_id for entry in response.below] == ["u2", "u1"]
        assert [entry.rank for entry in response.below] == [4, 5]
    finally:
        channel.close()


def test_percentile_with_ties():
    """Test percentile calculation with tied scores."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import pytest

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "percentile_ties_test"
        # Create: u1=100, u2=100 (tied), u3=50, u4=50 (tied), u5=10
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="u1", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="u2", score=100
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="u3", score=50
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="u4", score=50
        ))
        stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
            board_name=board_name, user_id="u5", score=10
        ))
        
        # u5 (score=10): 0 users below -> 0%
        u5 = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u5"
        ))
        assert u5.percentile == pytest.approx(0.0, abs=0.01)
        
        # u3 (score=50): 1 user below (u5) -> 20%
        u3 = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u3"
        ))
        assert u3.percentile == pytest.approx(20.0, abs=0.01)
    finally:
        channel.close()


def test_concurrent_updates():
    """Test that concurrent updates are handled correctly."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import threading

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "concurrent_test"
        results = []
        
        def update_user(user_id, score):
            try:
                response = stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                    board_name=board_name, user_id=user_id, score=score
                ))
                results.append((user_id, response.rank))
            except Exception:
                results.append((user_id, None))
        
        # Concurrent updates
        threads = []
        for i in range(10):
            t = threading.Thread(target=update_user, args=(f"u{i}", i * 10))
            threads.append(t)
            t.start()
        
        for t in threads:
            t.join()
        
        # All updates should succeed
        assert len(results) == 10
        assert all(r[1] is not None for r in results)
        
        # Verify final state
        final_rank = stub.GetRank(leaderboard_pb2.GetRankRequest(
            board_name=board_name, user_id="u9"
        ))
        assert final_rank.rank == 1  # Highest score should be rank 1
    finally:
        channel.close()


def test_statistics_stddev():
    """Test standard deviation calculation in statistics."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import pytest
    import math

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "stddev_test"
        # Scores: 10, 20, 30, 40, 50
        # Mean = 30, Variance = sum((x-30)^2)/5 = (400+100+0+100+400)/5 = 200
        # StdDev = sqrt(200) ≈ 14.14
        for i, score in enumerate([10, 20, 30, 40, 50], 1):
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name, user_id=f"u{i}", score=score
            ))
        
        stats = stub.GetStatistics(leaderboard_pb2.StatisticsRequest(
            board_name=board_name
        ))
        
        expected_stddev = math.sqrt(200)  # ≈ 14.14
        assert stats.score_stddev == pytest.approx(expected_stddev, abs=0.1)
    finally:
        channel.close()


def test_median_even_count():
    """Test median calculation with even number of users."""
    import grpc
    import leaderboard_pb2
    import leaderboard_pb2_grpc
    import pytest

    channel = grpc.insecure_channel("127.0.0.1:5328")
    stub = leaderboard_pb2_grpc.LeaderboardStub(channel)

    try:
        board_name = "median_even_test"
        # Scores: 10, 20, 30, 40
        # Median = (20 + 30) / 2 = 25
        for i, score in enumerate([10, 20, 30, 40], 1):
            stub.UpdateScore(leaderboard_pb2.UpdateScoreRequest(
                board_name=board_name, user_id=f"u{i}", score=score
            ))
        
        stats = stub.GetStatistics(leaderboard_pb2.StatisticsRequest(
            board_name=board_name
        ))
        
        assert stats.median_score == pytest.approx(25.0, abs=0.01)
    finally:
        channel.close()
