import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import ValidationError
from app.schemas.mcp import (
    MCPToolsListResponse,
    MCPToolDefinition,
    MCPToolCallRequest,
    MCPToolCallResponse,
    MCPTextContent
)
from app.schemas.hazard import HazardProfileRequest, SimulateEventRequest
from app.services.hazard_service import evaluate_hazard, simulate_event

logger = logging.getLogger("j_resilience_gis_api")

router = APIRouter()

# JSON Schema for coordinates
coordinate_schema = {
    "type": "object",
    "properties": {
        "lat": {
            "type": "number", 
            "minimum": -90.0,
            "maximum": 90.0,
            "description": "Latitude in decimal degrees (WGS84)"
        },
        "lon": {
            "type": "number", 
            "minimum": -180.0,
            "maximum": 180.0,
            "description": "Longitude in decimal degrees (WGS84)"
        }
    },
    "required": ["lat", "lon"]
}

# Define the tools catalog
TOOLS_CATALOG = [
    MCPToolDefinition(
        name="get_location_hazard_profile",
        description=(
            "Evaluate geological hazards (seismic, tsunami, landslide, and Ju-setsu compliance) "
            "for a specific location (lat/lon), building structural material, and construction year."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "coordinate": coordinate_schema,
                "building_structure": {
                    "type": "string",
                    "enum": ["W", "RC", "SRC", "S"],
                    "description": "Building structural material code: 'W' (Wood), 'RC' (Reinforced Concrete), 'SRC' (Steel Reinforced Concrete), 'S' (Steel)"
                },
                "building_year": {
                    "type": "integer",
                    "minimum": 1800,
                    "maximum": 2100,
                    "description": "Year the building was constructed"
                }
            },
            "required": ["coordinate", "building_structure", "building_year"]
        }
    ),
    MCPToolDefinition(
        name="simulate_event_impact",
        description=(
            "Simulate the impact of a hypothetical earthquake. Calculates the JMA Shindo "
            "seismic intensity, damage probability, and lists specific structural vulnerability warnings."
        ),
        inputSchema={
            "type": "object",
            "properties": {
                "coordinate": coordinate_schema,
                "magnitude": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 10.0,
                    "description": "Earthquake magnitude (Mw or Mj)"
                },
                "depth_km": {
                    "type": "number",
                    "minimum": 0.0,
                    "maximum": 1000.0,
                    "description": "Focal depth in kilometers"
                }
            },
            "required": ["coordinate", "magnitude", "depth_km"]
        }
    )
]

@router.get(
    "/tools/list",
    response_model=MCPToolsListResponse,
    status_code=status.HTTP_200_OK,
    summary="List available MCP tools",
    description="Returns a list of all tools supported by this J-Resilience GIS MCP server."
)
async def list_tools():
    logger.info("Listing MCP tools")
    return MCPToolsListResponse(tools=TOOLS_CATALOG)

@router.post(
    "/tools/call",
    response_model=MCPToolCallResponse,
    status_code=status.HTTP_200_OK,
    summary="Invoke an MCP tool",
    description="Invokes the specified tool with arguments and returns the result formatted in markdown."
)
async def call_tool(payload: MCPToolCallRequest):
    logger.info("Calling MCP tool: %s", payload.name)
    
    if payload.name == "get_location_hazard_profile":
        try:
            # Validate input using Pydantic model
            request_data = HazardProfileRequest(**payload.arguments)
        except ValidationError as val_err:
            logger.warning("Validation error on tool get_location_hazard_profile: %s", val_err)
            return MCPToolCallResponse(
                content=[MCPTextContent(text=f"### Input Validation Error\n\n{str(val_err)}")],
                isError=True
            )
        
        try:
            data = evaluate_hazard(
                lat=request_data.coordinate.lat,
                lon=request_data.coordinate.lon,
                building_structure=request_data.building_structure,
                building_year=request_data.building_year
            )
            
            # Format recommendations
            recs_list = data["recommendations"]
            formatted_recs = "\n".join([f"- {r}" for r in recs_list]) if recs_list else "*No critical recommendations.*"
            
            # Format disclosure recommendations
            disc_list = data["jusetsu"]["disclosure_recommendations"]
            formatted_disc = "\n".join([f"- {d}" for d in disc_list]) if disc_list else "*No specific statutory disclosures required.*"
            
            structure_mapping = {
                "W": "Wood (W)",
                "RC": "Reinforced Concrete (RC)",
                "SRC": "Steel Reinforced Concrete (SRC)",
                "S": "Steel (S)"
            }
            struct_str = structure_mapping.get(request_data.building_structure, request_data.building_structure)
            
            markdown_content = f"""# J-Resilience Hazard Profile Analysis

## 📍 Location & Structure Info
- **Latitude**: `{request_data.coordinate.lat}`
- **Longitude**: `{request_data.coordinate.lon}`
- **Structure Material**: `{struct_str}`
- **Construction Year**: `{request_data.building_year}`

## 🛡️ Overall Safety Score: **{data['overall_safety_score']} / 100.0**

### 🏢 Seismic Risk
- **Soil Amplification Factor**: `{data['seismic']['soil_amplification_factor']}`
- **Resonance Warning**: `{"⚠️ YES" if data['seismic']['structural_resonance_warning'] else "✅ None"}`
- **Shin-Taishin Compliance**: `{"✅ Compliant (Post-1981)" if data['seismic']['Compliance_Shin_Taishin'] else "⚠️ Non-compliant (Pre-1981 Kyu-Taishin)"}`

### 🌊 Tsunami Risk
- **Predicted Inundation Depth**: `{data['tsunami']['inundation_depth_meters']} meters`
- **Evacuation Zone Status**: `{"🚨 INSIDE designated tsunami evacuation zone" if data['tsunami']['evacuation_zone'] else "✅ OUTSIDE evacuation zone"}`

### ⛰️ Landslide Risk
- **Landslide Alert Zone Status**: `{"🚨 INSIDE hazard alert zone" if data['landslide']['warning_zone'] else "✅ OUTSIDE alert zone"}`

### 📜 Ju-Setsu (Statutory Disclosure) Compliance
- **Disaster Alert Zone**: `{"⚠️ YES" if data['jusetsu']['is_disaster_alert_zone'] else "✅ NO"}`
- **Statutory Disclosure Required**: `{"🚨 REQUIRED" if data['jusetsu']['statutory_disclosure_required'] else "✅ NOT REQUIRED"}`
- **Disclosure Clause Recommendations**:
{formatted_disc}

### 📋 Safety Recommendations
{formatted_recs}
"""
            return MCPToolCallResponse(content=[MCPTextContent(text=markdown_content)], isError=False)
            
        except Exception as err:
            logger.error("Error executing get_location_hazard_profile: %s", str(err), exc_info=True)
            return MCPToolCallResponse(
                content=[MCPTextContent(text="An error occurred while evaluating the hazard profile.")],
                isError=True
            )
            
    elif payload.name == "simulate_event_impact":
        try:
            # Validate input using Pydantic model
            request_data = SimulateEventRequest(**payload.arguments)
        except ValidationError as val_err:
            logger.warning("Validation error on tool simulate_event_impact: %s", val_err)
            return MCPToolCallResponse(
                content=[MCPTextContent(text=f"### Input Validation Error\n\n{str(val_err)}")],
                isError=True
            )
            
        try:
            data = simulate_event(
                lat=request_data.coordinate.lat,
                lon=request_data.coordinate.lon,
                magnitude=request_data.magnitude,
                depth_km=request_data.depth_km
            )
            
            # Format structural warnings
            warns_list = data["structural_warnings"]
            formatted_warns = "\n".join([f"- {w}" for w in warns_list]) if warns_list else "*No critical structural warnings.*"
            
            markdown_content = f"""# Earthquake Simulation Impact Analysis

## 📊 Simulation Parameters
- **Center Coordinate**: `{request_data.coordinate.lat}`, `{request_data.coordinate.lon}`
- **Hypothetical Magnitude**: `{request_data.magnitude} Mw/Mj`
- **Focal Depth**: `{request_data.depth_km} km`

## 💥 Simulated Impact Results
- **Estimated JMA Shindo (Intensity)**: **{data['intensity_shindo']}**
- **Structural Damage Probability**: **{round(data['damage_probability'] * 100, 1)}%**

### ⚠️ Structural Vulnerability Warnings
{formatted_warns}
"""
            return MCPToolCallResponse(content=[MCPTextContent(text=markdown_content)], isError=False)
            
        except Exception as err:
            logger.error("Error executing simulate_event_impact: %s", str(err), exc_info=True)
            return MCPToolCallResponse(
                content=[MCPTextContent(text="An error occurred while simulating the earthquake event.")],
                isError=True
            )
            
    else:
        logger.warning("Tool not found: %s", payload.name)
        return MCPToolCallResponse(
            content=[MCPTextContent(text=f"Tool '{payload.name}' not found on this server.")],
            isError=True
        )
