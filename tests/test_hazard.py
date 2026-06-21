import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.services.hazard_service import evaluate_hazard, simulate_event, haversine_distance

client = TestClient(app)

def test_haversine_distance():
    # Distance between Earth Cape and Muroran-dake should be around 10.2 km
    dist = haversine_distance(42.3080, 141.0020, 42.3995, 141.0083)
    assert 10.0 <= dist <= 10.5

def test_evaluate_hazard_earth_cape():
    # Exactly at Earth Cape
    res = evaluate_hazard(42.3080, 141.0020, "RC", 1990)
    assert res["tsunami"]["evacuation_zone"] is True
    assert res["tsunami"]["inundation_depth_meters"] == 3.5
    assert res["seismic"]["soil_amplification_factor"] == 1.4
    assert res["jusetsu"]["is_disaster_alert_zone"] is True
    assert res["jusetsu"]["statutory_disclosure_required"] is True
    assert len(res["recommendations"]) >= 1
    assert "Tsunami hazard warning near Earth Cape" in res["recommendations"][0]
    # Score calculation: 100 - 40 (tsunami) = 60
    assert res["overall_safety_score"] == 60.0

def test_evaluate_hazard_muroran_dake():
    # Exactly at Muroran-dake
    res = evaluate_hazard(42.3995, 141.0083, "RC", 1990)
    assert res["landslide"]["warning_zone"] is True
    assert res["seismic"]["soil_amplification_factor"] == 1.8
    assert res["jusetsu"]["is_disaster_alert_zone"] is True
    assert len(res["recommendations"]) >= 1
    assert "Landslide hazard alert near Muroran-dake" in res["recommendations"][0]
    # Score calculation: 100 - 30 (landslide) = 70
    assert res["overall_safety_score"] == 70.0

def test_evaluate_hazard_kyu_taishin():
    # Pre-1981 building in a safe area
    res = evaluate_hazard(42.3500, 141.0500, "W", 1975)
    assert res["seismic"]["Compliance_Shin_Taishin"] is False
    assert res["seismic"]["structural_resonance_warning"] is True
    # Score calculation: 100 - 20 (kyu-taishin) = 80
    assert res["overall_safety_score"] == 80.0

def test_evaluate_hazard_safe_area():
    # Far from both (e.g. lat 42.35, lon 141.1)
    res = evaluate_hazard(42.3500, 141.1000, "RC", 2000)
    assert res["tsunami"]["evacuation_zone"] is False
    assert res["landslide"]["warning_zone"] is False
    assert res["seismic"]["soil_amplification_factor"] == 1.0
    assert res["seismic"]["Compliance_Shin_Taishin"] is True
    assert res["seismic"]["structural_resonance_warning"] is False
    assert res["overall_safety_score"] == 100.0

def test_simulate_event():
    res = simulate_event(42.3080, 141.0020, 7.5, 10.0)
    assert 0.0 <= res["intensity_shindo"] <= 7.0
    assert 0.0 <= res["damage_probability"] <= 1.0
    assert isinstance(res["structural_warnings"], list)

def test_api_hazard_profile():
    payload = {
        "coordinate": {"lat": 42.3080, "lon": 141.0020},
        "building_structure": "RC",
        "building_year": 1990
    }
    response = client.post("/api/hazard/profile", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "overall_safety_score" in data
    assert data["tsunami"]["evacuation_zone"] is True

def test_api_hazard_simulate():
    payload = {
        "coordinate": {"lat": 42.3080, "lon": 141.0020},
        "magnitude": 7.0,
        "depth_km": 15.0
    }
    response = client.post("/api/hazard/simulate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "intensity_shindo" in data
    assert "damage_probability" in data

def test_mcp_tools_list():
    response = client.get("/api/tools/list")
    assert response.status_code == 200
    data = response.json()
    assert "tools" in data
    tool_names = [t["name"] for t in data["tools"]]
    assert "get_location_hazard_profile" in tool_names
    assert "simulate_event_impact" in tool_names

def test_mcp_tools_call_hazard_profile():
    payload = {
        "name": "get_location_hazard_profile",
        "arguments": {
            "coordinate": {"lat": 42.3080, "lon": 141.0020},
            "building_structure": "RC",
            "building_year": 1990
        }
    }
    response = client.post("/api/tools/call", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["isError"] is False
    assert len(data["content"]) == 1
    assert "J-Resilience Hazard Profile Analysis" in data["content"][0]["text"]

def test_mcp_tools_call_simulate_event():
    payload = {
        "name": "simulate_event_impact",
        "arguments": {
            "coordinate": {"lat": 42.3080, "lon": 141.0020},
            "magnitude": 7.0,
            "depth_km": 15.0
        }
    }
    response = client.post("/api/tools/call", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["isError"] is False
    assert len(data["content"]) == 1
    assert "Earthquake Simulation Impact Analysis" in data["content"][0]["text"]
