import json
import os
import socket
import subprocess
import time
import uuid
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pytest


QUEEN_FAILURE_ACTIONS = {"queen-check-needed", "requeen-needed", "requeening-needed", "urgent-inspection"}
SWARM_ACTIONS = {"routine-monitor", "swarm-management-needed", "swarm-management", "manage-swarm-preparation"}
VALID_PRIORITIES = {"routine", "medium", "high", "emergency"}


def _find_free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _app_dir():
    candidates = [
        Path(os.environ.get("APP_DIR", "")),
        Path("/app"),
        Path("/app/environment/app"),
        Path(__file__).resolve().parents[1] / "environment" / "app",
    ]
    for candidate in candidates:
        if candidate and (candidate / "package.json").exists():
            return candidate.resolve()
    raise AssertionError("Could not locate the apiary app directory")


def _request(base_url, method, path, payload=None, expected=200):
    body = None
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")

    request = Request(f"{base_url}{path}", data=body, headers=headers, method=method)
    try:
        with urlopen(request, timeout=10) as response:
            status = response.status
            raw = response.read().decode("utf-8")
    except HTTPError as exc:
        status = exc.code
        raw = exc.read().decode("utf-8")

    parsed = json.loads(raw) if raw else {}
    assert status == expected, f"{method} {path} returned {status}: {parsed}"
    return parsed


def _created_record(response):
    assert isinstance(response, dict) and isinstance(response.get("data"), dict), response
    return response["data"]


@pytest.fixture(scope="session")
def api_server():
    """Start the app through its public HTTP API against an isolated Mongo database."""
    port = _find_free_port()
    db_name = f"queen_failure_swarm_pytest_{uuid.uuid4().hex}"
    env = os.environ.copy()
    env.update(
        {
            "PORT": str(port),
            "MONGO_URI": f"mongodb://127.0.0.1:27017/{db_name}",
            "NODE_ENV": "test",
        }
    )
    process = subprocess.Popen(
        ["npm", "start"],
        cwd=_app_dir(),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    base_url = f"http://127.0.0.1:{port}"

    try:
        deadline = time.time() + 30
        last_error = ""
        while time.time() < deadline:
            if process.poll() is not None:
                output = process.stdout.read() if process.stdout else ""
                raise RuntimeError(f"API server exited early:\n{output}")
            try:
                _request(base_url, "GET", "/health")
                break
            except Exception as exc:
                last_error = str(exc)
                time.sleep(0.25)
        else:
            raise RuntimeError(f"API server did not become healthy: {last_error}")

        yield base_url
    finally:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


@pytest.fixture
def factory(api_server):
    """Create public API records with unique tags so tests stay black-box and isolated."""
    prefix = uuid.uuid4().hex[:8].upper()
    counter = {"value": 0}

    def unique(label):
        counter["value"] += 1
        return f"{prefix}-{label}-{counter['value']}"

    def create_apiary(label="YARD"):
        return _created_record(
            _request(
                api_server,
                "POST",
                "/api/apiaries",
                {
                    "name": f"Queen Swarm {unique(label)}",
                    "region": "Behavioral Test Region",
                    "floralZone": "orchard-belt",
                    "pesticideAlertRadiusKm": 4,
                    "treatmentThresholds": {
                        "varroaMitesPer100Bees": 3,
                        "minimumFoodStoresKg": 5,
                        "minimumBroodFrames": 3,
                    },
                },
                expected=201,
            )
        )

    def create_hive(apiary_id, label="HIVE", pollination=False):
        return _created_record(
            _request(
                api_server,
                "POST",
                "/api/hives",
                {
                    "apiary": apiary_id,
                    "tag": unique(label),
                    "hiveType": "langstroth",
                    "queenYear": 2025,
                    "useForPollination": pollination,
                    "status": "active",
                },
                expected=201,
            )
        )

    def create_inspection(hive_id, inspected_at, **overrides):
        payload = {
            "hive": hive_id,
            "inspectedAt": inspected_at,
            "colonyStrength": "medium",
            "broodFrames": 4,
            "broodPattern": "solid",
            "queenSeen": True,
            "queenCells": "none",
            "foodStoresKg": 7,
            "varroaMitesPer100Bees": 1,
            "smallHiveBeetleCount": 0,
            "diseaseSigns": [],
            "temperament": "calm",
            "notes": "Behavioral pytest inspection.",
        }
        payload.update(overrides)
        return _created_record(_request(api_server, "POST", "/api/inspections", payload, expected=201))

    def create_event(apiary_id, event_type, event_date="2035-04-30T08:00:00.000Z", severity="medium"):
        return _created_record(
            _request(
                api_server,
                "POST",
                "/api/forage-events",
                {
                    "apiary": apiary_id,
                    "eventDate": event_date,
                    "eventType": event_type,
                    "severity": severity,
                    "distanceKm": 1,
                    "notes": f"Behavioral pytest {event_type}.",
                },
                expected=201,
            )
        )

    def preview(apiary_id, **params):
        query = {"apiaryId": apiary_id, **params}
        return _request(api_server, "GET", f"/api/recommendations/preview?{urlencode(query)}")

    return {
        "create_apiary": create_apiary,
        "create_hive": create_hive,
        "create_inspection": create_inspection,
        "create_event": create_event,
        "preview": preview,
    }


def _items_by_tag(response):
    assert isinstance(response, dict), response
    assert isinstance(response.get("data"), list), response
    items = {}
    for item in response["data"]:
        _assert_recommendation_schema(item)
        items[item["hive"]["tag"]] = item
    return items


def _assert_recommendation_schema(item):
    assert isinstance(item, dict), item
    assert isinstance(item.get("hive"), dict), item
    assert isinstance(item.get("apiary"), dict), item
    assert isinstance(item.get("latestInspection"), dict), item
    assert isinstance(item.get("recommendedAction"), str) and item["recommendedAction"], item
    assert isinstance(item.get("riskScore"), (int, float)) and not isinstance(item.get("riskScore"), bool), item
    assert 0 <= item["riskScore"] <= 100, item
    assert item.get("priority") in VALID_PRIORITIES, item
    assert isinstance(item.get("reasons"), list) and item["reasons"], item
    assert all(isinstance(reason, str) and reason.strip() for reason in item["reasons"]), item
    assert isinstance(item.get("suggestedInterventions"), list) and item["suggestedInterventions"], item
    assert all(isinstance(step, str) and step.strip() for step in item["suggestedInterventions"]), item


def _all_text(value):
    if isinstance(value, dict):
        return " ".join(_all_text(child) for child in value.values())
    if isinstance(value, list):
        return " ".join(_all_text(child) for child in value)
    return "" if value is None else str(value)


def _text(item):
    return _all_text(item).lower()


def _reason_text(item):
    return _all_text(item.get("reasons", [])).lower()


def test_swarm_preparation_and_queen_failure_receive_different_recommendations(factory):
    """Queen cells in a strong growing hive with congestion should not be treated like queen failure."""
    apiary = factory["create_apiary"]("COMPARE")
    failure_hive = factory["create_hive"](apiary["_id"], "FAILURE")
    swarm_hive = factory["create_hive"](apiary["_id"], "SWARM")

    factory["create_inspection"](
        failure_hive["_id"],
        "2035-04-20T08:00:00.000Z",
        colonyStrength="weak",
        broodFrames=1,
        broodPattern="spotty",
        queenSeen=False,
        queenCells="emergency",
        notes="Queen absent with poor brood continuity.",
    )
    factory["create_inspection"](
        swarm_hive["_id"],
        "2035-04-10T08:00:00.000Z",
        colonyStrength="medium",
        broodFrames=4,
        broodPattern="solid",
        queenSeen=True,
        queenCells="none",
        notes="Earlier spring baseline inspection.",
    )
    factory["create_inspection"](
        swarm_hive["_id"],
        "2035-04-20T08:00:00.000Z",
        colonyStrength="strong",
        broodFrames=9,
        broodPattern="solid",
        queenSeen=True,
        queenCells="swarm",
        notes="Later spring inspection with swarm cells.",
    )
    factory["create_event"](apiary["_id"], "nectar-flow", severity="high")

    results = _items_by_tag(factory["preview"](apiary["_id"], recentDays=45))
    failure = results[failure_hive["tag"]]
    swarm = results[swarm_hive["tag"]]

    assert failure["recommendedAction"] in QUEEN_FAILURE_ACTIONS
    assert swarm["recommendedAction"] in SWARM_ACTIONS
    assert swarm["recommendedAction"] != failure["recommendedAction"]
    assert failure["riskScore"] > swarm["riskScore"], (failure, swarm)
    assert swarm["latestInspection"]["queenSeen"] is True
    assert swarm["latestInspection"]["broodPattern"] == "solid"
    assert swarm["latestInspection"]["queenCells"] == "swarm"
    assert swarm["latestInspection"]["colonyStrength"] == "strong"
    swarm_reasons = _reason_text(swarm)
    assert any(word in swarm_reasons for word in ("swarm", "preparation")), swarm
    assert any(word in swarm_reasons for word in ("cell", "cells")), swarm
    assert any(word in swarm_reasons for word in ("strong", "strength")), swarm
    assert any(word in swarm_reasons for word in ("congestion", "congested", "crowded")), swarm
    assert any(word in swarm_reasons for word in ("growth", "growing", "buildup", "higher")), swarm
    assert "queen" in _reason_text(failure), failure
    assert any(word in _reason_text(failure) for word in ("absent", "not seen", "not spotted", "missing", "failure")), failure
    assert any(word in _reason_text(failure) for word in ("brood", "pattern", "none", "poor", "spotty")), failure


def test_swarm_preparation_uses_recent_growth_history(factory):
    """A hive with rapid brood growth should carry stronger swarm-prep reasoning than a flat-history hive."""
    apiary = factory["create_apiary"]("GROWTH")
    growing_hive = factory["create_hive"](apiary["_id"], "GROWING")
    flat_hive = factory["create_hive"](apiary["_id"], "FLAT")

    for hive, earlier_brood, note in (
        (growing_hive, 4, "Earlier baseline before rapid spring buildup."),
        (flat_hive, 9, "Earlier inspection already had the same brood count."),
    ):
        factory["create_inspection"](
            hive["_id"],
            "2035-04-10T08:00:00.000Z",
            colonyStrength="medium",
            broodFrames=earlier_brood,
            broodPattern="solid",
            queenSeen=True,
            queenCells="none",
            notes=note,
        )
        factory["create_inspection"](
            hive["_id"],
            "2035-04-20T08:00:00.000Z",
            colonyStrength="strong",
            broodFrames=9,
            broodPattern="solid",
            queenSeen=True,
            queenCells="swarm",
            foodStoresKg=9,
            varroaMitesPer100Bees=0.8,
            notes="Latest inspection shows a strong queenright colony with swarm cells.",
        )

    results = _items_by_tag(factory["preview"](apiary["_id"], recentDays=45))
    growing = results[growing_hive["tag"]]
    flat = results[flat_hive["tag"]]

    assert growing["recommendedAction"] in SWARM_ACTIONS
    assert growing["riskScore"] > flat["riskScore"], (growing, flat)
    assert any(word in _reason_text(growing) for word in ("growth", "growing", "buildup", "higher")), growing


def test_queen_failure_reasoning_distinguishes_absence_from_swarm_cells(factory):
    """A weak hive with no queen sighting and failing brood should explain queen failure risk."""
    apiary = factory["create_apiary"]("FAILURE")
    hive = factory["create_hive"](apiary["_id"], "FAILURE")
    factory["create_inspection"](
        hive["_id"],
        "2035-05-01T08:00:00.000Z",
        colonyStrength="weak",
        broodFrames=0,
        broodPattern="none",
        queenSeen=False,
        queenCells="supersedure",
        notes="No eggs or open brood found after a poor inspection.",
    )

    item = _items_by_tag(factory["preview"](apiary["_id"], recentDays=45))[hive["tag"]]

    assert item["recommendedAction"] in QUEEN_FAILURE_ACTIONS
    assert item["recommendedAction"] not in {"routine-monitor", "swarm-management-needed", "swarm-management", "manage-swarm-preparation"}
    assert item["riskScore"] >= 40, item
    assert "queen" in _reason_text(item), item
    assert any(word in _reason_text(item) for word in ("absent", "not seen", "not spotted", "missing", "failure", "failing")), item
    assert any(word in _reason_text(item) for word in ("brood", "pattern", "none", "poor")), item


def test_queen_not_seen_with_solid_brood_is_less_severe_than_poor_brood_absence(factory):
    """Missing the queen visually should be less severe when solid brood shows continuity."""
    apiary = factory["create_apiary"]("CHECK")
    solid_brood_hive = factory["create_hive"](apiary["_id"], "SOLID")
    poor_brood_hive = factory["create_hive"](apiary["_id"], "POOR")
    factory["create_inspection"](
        solid_brood_hive["_id"],
        "2035-05-03T08:00:00.000Z",
        colonyStrength="medium",
        broodFrames=5,
        broodPattern="solid",
        queenSeen=False,
        queenCells="none",
        notes="Queen not spotted during a quick inspection, but brood remains solid.",
    )
    factory["create_inspection"](
        poor_brood_hive["_id"],
        "2035-05-03T08:00:00.000Z",
        colonyStrength="weak",
        broodFrames=1,
        broodPattern="spotty",
        queenSeen=False,
        queenCells="emergency",
        notes="Queen not spotted and brood continuity is poor.",
    )

    results = _items_by_tag(factory["preview"](apiary["_id"], recentDays=45))
    solid = results[solid_brood_hive["tag"]]
    poor = results[poor_brood_hive["tag"]]

    assert solid["recommendedAction"] in {"routine-monitor", "queen-check-needed"}
    assert solid["recommendedAction"] not in {"requeen-needed", "requeening-needed", "swarm-management-needed", "swarm-management", "manage-swarm-preparation"}
    assert poor["recommendedAction"] in QUEEN_FAILURE_ACTIONS
    assert poor["riskScore"] > solid["riskScore"], (poor, solid)
    assert solid["latestInspection"]["broodPattern"] == "solid"
    assert poor["latestInspection"]["broodPattern"] == "spotty"


def test_routine_monitoring_for_healthy_non_congested_colony(factory):
    """A queenright hive with solid brood and no queen cells should stay on routine monitoring."""
    apiary = factory["create_apiary"]("ROUTINE")
    hive = factory["create_hive"](apiary["_id"], "ROUTINE")
    factory["create_inspection"](
        hive["_id"],
        "2035-05-04T08:00:00.000Z",
        colonyStrength="medium",
        broodFrames=4,
        broodPattern="solid",
        queenSeen=True,
        queenCells="none",
        foodStoresKg=8,
        varroaMitesPer100Bees=0.8,
        notes="Healthy inspection with normal space and no swarm cells.",
    )

    item = _items_by_tag(factory["preview"](apiary["_id"], recentDays=45))[hive["tag"]]

    assert item["recommendedAction"] == "routine-monitor"
    assert item["riskScore"] < 30, item
    assert "swarm" not in item["recommendedAction"]
    assert "requeen" not in item["recommendedAction"]


def test_latest_inspection_overrides_stale_queen_failure_signal(factory):
    """An older queen-failure inspection should not drive the recommendation after a healthy latest inspection."""
    apiary = factory["create_apiary"]("LATEST")
    hive = factory["create_hive"](apiary["_id"], "LATEST")
    factory["create_inspection"](
        hive["_id"],
        "2035-04-01T08:00:00.000Z",
        colonyStrength="weak",
        broodFrames=1,
        broodPattern="spotty",
        queenSeen=False,
        queenCells="emergency",
        notes="Old record of queen failure concern.",
    )
    factory["create_inspection"](
        hive["_id"],
        "2035-05-05T08:00:00.000Z",
        colonyStrength="strong",
        broodFrames=6,
        broodPattern="solid",
        queenSeen=True,
        queenCells="none",
        foodStoresKg=9,
        varroaMitesPer100Bees=1,
        notes="Latest inspection found a queenright colony.",
    )

    item = _items_by_tag(factory["preview"](apiary["_id"], recentDays=45))[hive["tag"]]

    assert item["recommendedAction"] == "routine-monitor"
    assert item["latestInspection"]["queenSeen"] is True
    assert item["latestInspection"]["broodPattern"] == "solid"
    assert item["riskScore"] < 30, item
