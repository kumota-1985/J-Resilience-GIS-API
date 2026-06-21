import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_jusetsu_disclosure_earth_cape():
    """
    1. Ju-setsu statutory disclosure check (Earth Cape):
       - Perform a coordinate query near Earth Cape (lat 42.3080, lon 141.0020).
       - Assert that tsunami.evacuation_zone is True and overall_safety_score is low.
       - Assert that jusetsu.statutory_disclosure_required is True and a recommendation warning about Tsunami hazard is present.
    """
    payload = {
        "coordinate": {"lat": 42.3080, "lon": 141.0020},
        "building_structure": "RC",
        "building_year": 1990
    }
    response = client.post("/api/hazard/profile", json=payload)
    assert response.status_code == 200
    data = response.json()
    
    # Assertions
    assert data["tsunami"]["evacuation_zone"] is True
    assert data["overall_safety_score"] < 70.0  # Overall safety score is low (specifically 60.0)
    assert data["jusetsu"]["statutory_disclosure_required"] is True
    
    # Check if a recommendation warning about Tsunami hazard is present
    tsunami_warnings = [rec for rec in data["recommendations"] if "Tsunami" in rec]
    assert len(tsunami_warnings) >= 1
    assert "Earth Cape" in tsunami_warnings[0]


def test_jusetsu_disclosure_muroran_dake():
    """
    2. Ju-setsu statutory disclosure check (Muroran-dake):
       - Query near Muroran-dake (lat 42.3995, lon 141.0083).
       - Assert that landslide.warning_zone is True.
       - Assert that jusetsu.statutory_disclosure_required is True.
    """
    payload = {
        "coordinate": {"lat": 42.3995, "lon": 141.0083},
        "building_structure": "RC",
        "building_year": 1990
    }
    response = client.post("/api/hazard/profile", json=payload)
    assert response.status_code == 200
    data = response.json()
    
    # Assertions
    assert data["landslide"]["warning_zone"] is True
    assert data["jusetsu"]["statutory_disclosure_required"] is True


def test_shin_taishin_code_era_validation():
    """
    3. Shin-Taishin Code Era validation:
       - Query for a building constructed in 1978 (pre-1981 Kyu-Taishin). Assert that seismic.Compliance_Shin_Taishin is False.
       - Query for a building constructed in 1985 (post-1981 Shin-Taishin). Assert that seismic.Compliance_Shin_Taishin is True.
    """
    # Case 1: Pre-1981 (e.g., 1978)
    payload_1978 = {
        "coordinate": {"lat": 42.3500, "lon": 141.0500},
        "building_structure": "RC",
        "building_year": 1978
    }
    response_1978 = client.post("/api/hazard/profile", json=payload_1978)
    assert response_1978.status_code == 200
    data_1978 = response_1978.json()
    assert data_1978["seismic"]["Compliance_Shin_Taishin"] is False

    # Case 2: Post-1981 (e.g., 1985)
    payload_1985 = {
        "coordinate": {"lat": 42.3500, "lon": 141.0500},
        "building_structure": "RC",
        "building_year": 1985
    }
    response_1985 = client.post("/api/hazard/profile", json=payload_1985)
    assert response_1985.status_code == 200
    data_1985 = response_1985.json()
    assert data_1985["seismic"]["Compliance_Shin_Taishin"] is True


def test_seismic_simulation_checking():
    """
    4. Seismic Simulation checking:
       - Query /api/hazard/simulate with a magnitude 7.5 earthquake at depth 10km near Earth Cape.
       - Assert that intensity_shindo is high (e.g., Shindo 6 or 7) and damage_probability is high.
    """
    payload = {
        "coordinate": {"lat": 42.3080, "lon": 141.0020},
        "magnitude": 7.5,
        "depth_km": 10.0
    }
    response = client.post("/api/hazard/simulate", json=payload)
    assert response.status_code == 200
    data = response.json()
    
    # Assertions
    # Capped at 7.0 in service logic, which represents high intensity
    assert data["intensity_shindo"] >= 6.0
    assert data["damage_probability"] >= 0.8
