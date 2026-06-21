import math
from typing import List, Dict, Any

# Representative coordinates
EARTH_CAPE_LAT = 42.3080
EARTH_CAPE_LON = 141.0020
MURORAN_DAKE_LAT = 42.3995
MURORAN_DAKE_LON = 141.0083

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate the great-circle distance between two points on the Earth's surface
    using the Haversine formula. Returns distance in kilometers.
    """
    R = 6371.0  # Radius of the Earth in km
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = (math.sin(dlat / 2) ** 2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c

def evaluate_hazard(lat: float, lon: float, building_structure: str, building_year: int) -> Dict[str, Any]:
    """
    Evaluate geological hazards for a given coordinate, building structure, and construction year.
    Returns a dictionary structured to match HazardProfileResponse.
    """
    dist_earth_cape = haversine_distance(lat, lon, EARTH_CAPE_LAT, EARTH_CAPE_LON)
    dist_muroran_dake = haversine_distance(lat, lon, MURORAN_DAKE_LAT, MURORAN_DAKE_LON)
    
    # Defaults
    tsunami_inundation = 0.0
    tsunami_evacuation = False
    landslide_warning = False
    soil_amp = 1.0
    is_disaster_alert = False
    statutory_disclosure = False
    
    recommendations = []
    disclosure_recs = []
    
    in_tsunami_zone = False
    in_landslide_zone = False
    
    # 1. Earth Cape vicinity (within 5.0 km)
    if dist_earth_cape <= 5.0:
        in_tsunami_zone = True
        tsunami_inundation = 3.5
        tsunami_evacuation = True
        soil_amp = 1.4
        is_disaster_alert = True
        statutory_disclosure = True
        recommendations.append("Tsunami hazard warning near Earth Cape. Mandate safety drills.")
        disclosure_recs.append("Located within the designated Tsunami Inundation Hazard Area (expected depth 3.5m).")
        
    # 2. Muroran-dake vicinity (within 5.0 km)
    if dist_muroran_dake <= 5.0:
        in_landslide_zone = True
        landslide_warning = True
        soil_amp = 1.8
        is_disaster_alert = True
        # Under Real Estate Brokerage Act, landslide alert zones require statutory disclosure (Ju-setsu)
        statutory_disclosure = True
        recommendations.append("Landslide hazard alert near Muroran-dake. Inspect retaining walls.")
        disclosure_recs.append("Located within the Landslide Hazard Alert Zone (Sediment Disaster Alert Area).")

    # 3. Seismic compliance (Shin-Taishin)
    compliance_shin_taishin = building_year >= 1981
    
    # Trigger structural warnings and resonance susceptibility
    # Resonance risk is higher for older buildings, soft soil (high soil amplification),
    # or specific structural materials (e.g., wood 'W' or steel 'S' on soft soils)
    if not compliance_shin_taishin:
        structural_resonance_warning = True
        recommendations.append("Structural warning: Pre-1981 building (Kyu-Taishin) may not meet current seismic safety standards.")
        disclosure_recs.append("Building constructed pre-1981 (Kyu-Taishin); seismic performance verification recommended.")
    else:
        # For Shin-Taishin, resonance risk depends on soil amplification and structure
        if soil_amp >= 1.4 and building_structure in ["W", "S"]:
            structural_resonance_warning = True
            recommendations.append("Resonance warning: Flexible structure on high amplification soil. Seismic dampening is advised.")
        else:
            structural_resonance_warning = False

    # 4. Overall safety score calculation
    # Base: 100
    # Deductions:
    # - Tsunami zone: 40 points
    # - Landslide zone: 30 points
    # - Pre-1981 (Kyu-Taishin): 20 points
    score = 100.0
    if in_tsunami_zone:
        score -= 40.0
    if in_landslide_zone:
        score -= 30.0
    if not compliance_shin_taishin:
        score -= 20.0
        
    overall_safety_score = max(0.0, float(score))
    
    return {
        "overall_safety_score": overall_safety_score,
        "seismic": {
            "soil_amplification_factor": soil_amp,
            "structural_resonance_warning": structural_resonance_warning,
            "Compliance_Shin_Taishin": compliance_shin_taishin
        },
        "tsunami": {
            "inundation_depth_meters": tsunami_inundation,
            "evacuation_zone": tsunami_evacuation
        },
        "landslide": {
            "warning_zone": landslide_warning
        },
        "jusetsu": {
            "is_disaster_alert_zone": is_disaster_alert,
            "statutory_disclosure_required": statutory_disclosure,
            "disclosure_recommendations": disclosure_recs
        },
        "recommendations": recommendations
    }

def simulate_event(lat: float, lon: float, magnitude: float, depth_km: float) -> Dict[str, Any]:
    """
    Simulate the impact of a hypothetical earthquake.
    Returns a dictionary structured to match SimulateEventResponse.
    """
    # Epicenter is assumed at a representative fault center near Muroran (lat 42.35, lon 141.0)
    epicenter_lat = 42.35
    epicenter_lon = 141.0
    
    dist_km = haversine_distance(lat, lon, epicenter_lat, epicenter_lon)
    
    # Calculate hypocentral distance
    hypo_dist = math.sqrt(dist_km**2 + depth_km**2)
    hypo_dist = max(1.0, hypo_dist)
    
    # Ground motion attenuation relation (mock direct Shindo estimation)
    # Shindo increases with magnitude and decreases with log10 of hypocentral distance
    base_intensity = 1.5 * magnitude - 2.0 * math.log10(hypo_dist) - 0.002 * hypo_dist + 0.5
    
    # Adjust for local soil amplification factor based on location vicinities
    dist_earth_cape = haversine_distance(lat, lon, EARTH_CAPE_LAT, EARTH_CAPE_LON)
    dist_muroran_dake = haversine_distance(lat, lon, MURORAN_DAKE_LAT, MURORAN_DAKE_LON)
    
    soil_amp = 1.0
    if dist_earth_cape <= 5.0:
        soil_amp = 1.4
    elif dist_muroran_dake <= 5.0:
        soil_amp = 1.8
        
    # Scale intensity by local soil amplification
    intensity = base_intensity + 2.0 * math.log10(soil_amp)
    intensity_shindo = round(max(0.0, min(7.0, intensity)), 2)
    
    # Calculate probability of structural damage (ranges from 0.0 to 1.0)
    # Shindo < 4.5 rarely causes structural damage
    if intensity_shindo < 4.5:
        damage_probability = 0.0
    else:
        # Linearly scale probability from 0.0 at Shindo 4.5 to 1.0 at Shindo 7.0
        damage_probability = (intensity_shindo - 4.5) / (7.0 - 4.5)
        # Scale by soil amplification factor
        damage_probability = min(1.0, max(0.0, damage_probability * (soil_amp ** 0.5)))
        
    damage_probability = round(damage_probability, 3)
    
    # Structural vulnerability warnings
    structural_warnings = []
    if intensity_shindo >= 5.0:
        structural_warnings.append(f"Strong shaking (JMA Shindo {intensity_shindo}) expected. Non-structural elements may fall.")
    if intensity_shindo >= 6.0:
        structural_warnings.append("Severe shaking. Pre-1981 structures are at high risk of structural failure.")
    if soil_amp > 1.2:
        structural_warnings.append(f"High local soil amplification ({soil_amp}) may aggravate structural damage.")
        
    return {
        "intensity_shindo": intensity_shindo,
        "damage_probability": damage_probability,
        "structural_warnings": structural_warnings
    }
