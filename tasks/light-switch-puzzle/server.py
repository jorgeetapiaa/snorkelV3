
from flask import Flask, request, jsonify
from secret_data import SWITCHES, INITIAL_STATE



app = Flask(__name__)
state = list(INITIAL_STATE)
RESET_LIMIT = 20
reset_count = 0

@app.post("/reset")
def reset():
    global state, reset_count
    if reset_count >= RESET_LIMIT:
        return jsonify({"ok": False, "error": "reset limit exceeded", "limit": RESET_LIMIT}), 429
    reset_count += 1
    state = list(INITIAL_STATE)
    return jsonify({"ok": True, "remaining_resets": RESET_LIMIT - reset_count})

@app.post("/apply")
def apply():
    global state
    i = request.json["index"]
    row = SWITCHES[i]
    state = [s ^ r for s, r in zip(state, row)]
    return jsonify({"ok": True})

@app.get("/state")
def get_state():
    return jsonify({"state": state})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9999)
