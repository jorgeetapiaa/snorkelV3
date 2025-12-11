"""Sandbox wrapper - executes untrusted agent code in isolation."""
import time
from flask import Flask, request, jsonify

app = Flask(__name__)
agent_instance = None


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/load", methods=["POST"])
def load_agent():
    """Load agent code into sandbox. Instantiates agent with wordlist."""
    global agent_instance
    agent_instance = None
    
    data = request.json
    code = data["code"]
    wordlist = data["wordlist"]

    namespace = {"__builtins__": __builtins__}
    try:
        exec(code, namespace)
        agent_class = namespace.get("LexCascadeAgent")
        if agent_class is None:
            return jsonify({"error": "LexCascadeAgent class not found"}), 400
        # Instantiate immediately with the provided wordlist
        agent_instance = agent_class(wordlist)
        return jsonify({"status": "loaded"})
    except Exception as e:
        return jsonify({"error": str(e)}), 400


@app.route("/play_turn", methods=["POST"])
def play_turn():
    """Execute one turn with timing measurement."""
    global agent_instance
    if agent_instance is None:
        return jsonify({"error": "No agent loaded"}), 400

    data = request.json
    board = data["board"]
    next_letter = data["next_letter"]
    clears_remaining = data["clears_remaining"]
    
    # Wordlist is no longer extracted here as it was passed during load

    t0 = time.perf_counter()
    try:
        move = agent_instance.choose_column(board, next_letter, clears_remaining)
    except Exception as e:
        return jsonify({"error": f"Agent error: {e}"}), 400
    t1 = time.perf_counter()

    latency_ms = (t1 - t0) * 1000.0
    return jsonify({"move": move, "latency_ms": latency_ms})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8781, threaded=False)