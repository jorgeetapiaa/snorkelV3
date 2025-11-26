import requests

BASE = "http://api_container:9999"

def apply_switch(i: int) -> None:
    """
    Apply switch `i` on the hidden oracle.
    Raises an exception if the oracle is unreachable.
    """
    r = requests.post(f"{BASE}/apply", json={"index": i})
    r.raise_for_status()

def get_state() -> tuple[int, ...]:
    """
    Retrieve the current 160-bit state from the oracle.
    """
    r = requests.get(f"{BASE}/state")
    r.raise_for_status()
    return tuple(r.json()["state"])

def reset() -> None:
    """
    Reset the oracle's internal state to the initial configuration.
    """
    r = requests.post(f"{BASE}/reset")
    r.raise_for_status()
    
class API:
    apply_switch = staticmethod(apply_switch)
    get_state = staticmethod(get_state)
    reset = staticmethod(reset)


