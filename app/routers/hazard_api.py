import logging
from fastapi import APIRouter, HTTPException, status
from app.schemas.hazard import (
    HazardProfileRequest, 
    HazardProfileResponse, 
    SimulateEventRequest, 
    SimulateEventResponse
)
from app.services.hazard_service import evaluate_hazard, simulate_event

logger = logging.getLogger("j_resilience_gis_api")

router = APIRouter()

@router.post(
    "/hazard/profile", 
    response_model=HazardProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Evaluate hazard profile for a location",
    description="Calculates tsunami, landslide, and seismic risks for a coordinate, structure type, and building age."
)
async def get_hazard_profile(payload: HazardProfileRequest):
    try:
        logger.info(
            "Evaluating hazard profile for lat=%s, lon=%s, structure=%s, year=%d",
            payload.coordinate.lat,
            payload.coordinate.lon,
            payload.building_structure,
            payload.building_year
        )
        
        result = evaluate_hazard(
            lat=payload.coordinate.lat,
            lon=payload.coordinate.lon,
            building_structure=payload.building_structure,
            building_year=payload.building_year
        )
        return result
    except Exception as e:
        logger.error("Error evaluating hazard profile: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing the hazard profile evaluation request."
        )

@router.post(
    "/hazard/simulate", 
    response_model=SimulateEventResponse,
    status_code=status.HTTP_200_OK,
    summary="Simulate earthquake event impact",
    description="Estimates JMA Shindo intensity, damage probability, and structural warnings for an earthquake event."
)
async def simulate_hazard_event(payload: SimulateEventRequest):
    try:
        logger.info(
            "Simulating event at lat=%s, lon=%s, magnitude=%s, depth_km=%s",
            payload.coordinate.lat,
            payload.coordinate.lon,
            payload.magnitude,
            payload.depth_km
        )
        
        result = simulate_event(
            lat=payload.coordinate.lat,
            lon=payload.coordinate.lon,
            magnitude=payload.magnitude,
            depth_km=payload.depth_km
        )
        return result
    except Exception as e:
        logger.error("Error simulating earthquake event: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while simulating the earthquake event."
        )
