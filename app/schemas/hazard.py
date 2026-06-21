from pydantic import BaseModel, Field
from typing import List

class Coordinate(BaseModel):
    lat: float = Field(..., ge=-90.0, le=90.0, description="Latitude in decimal degrees (WGS84)")
    lon: float = Field(..., ge=-180.0, le=180.0, description="Longitude in decimal degrees (WGS84)")

class HazardProfileRequest(BaseModel):
    coordinate: Coordinate
    building_structure: str = Field(
        ..., 
        description="Building structural material code: 'W' (Wood), 'RC' (Reinforced Concrete), 'SRC' (Steel Reinforced Concrete), 'S' (Steel)"
    )
    building_year: int = Field(..., ge=1800, le=2100, description="Year the building was constructed")

class SeismicRisk(BaseModel):
    soil_amplification_factor: float = Field(..., ge=0.0, description="Surface soil amplification factor")
    structural_resonance_warning: bool = Field(..., description="True if building resonance with soil is likely")
    Compliance_Shin_Taishin: bool = Field(
        ..., 
        description="True if compliant with post-1981 New Seismic Design Standard (Shin-Taishin)"
    )

class TsunamiRisk(BaseModel):
    inundation_depth_meters: float = Field(..., ge=0.0, description="Predicted tsunami inundation depth in meters")
    evacuation_zone: bool = Field(..., description="True if location is inside a designated tsunami evacuation zone")

class LandslideRisk(BaseModel):
    warning_zone: bool = Field(..., description="True if location is inside a landslide hazard alert zone")

class JuSetsuCompliance(BaseModel):
    is_disaster_alert_zone: bool = Field(
        ..., 
        description="True if statutory disclosure is required under the Real Estate Brokerage Act for disaster zones"
    )
    statutory_disclosure_required: bool = Field(..., description="True if statutory disclosure of hazard risk is required")
    disclosure_recommendations: List[str] = Field(
        default_factory=list, 
        description="Recommended disclosure clauses or items for explanation of important matters (Ju-Setsu)"
    )

class HazardProfileResponse(BaseModel):
    overall_safety_score: float = Field(..., ge=0.0, le=100.0, description="Calculated overall safety score from 0 to 100")
    seismic: SeismicRisk
    tsunami: TsunamiRisk
    landslide: LandslideRisk
    jusetsu: JuSetsuCompliance
    recommendations: List[str] = Field(default_factory=list, description="General safety recommendations")

class SimulateEventRequest(BaseModel):
    coordinate: Coordinate
    magnitude: float = Field(..., ge=0.0, le=10.0, description="Earthquake magnitude (Mw or Mj)")
    depth_km: float = Field(..., ge=0.0, le=1000.0, description="Focal depth in kilometers")

class SimulateEventResponse(BaseModel):
    intensity_shindo: float = Field(..., ge=0.0, le=7.0, description="Estimated JMA seismic intensity (Shindo)")
    damage_probability: float = Field(..., ge=0.0, le=1.0, description="Estimated probability of structural damage (0.0 to 1.0)")
    structural_warnings: List[str] = Field(default_factory=list, description="Specific structural vulnerability warnings")
