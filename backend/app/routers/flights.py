from fastapi import APIRouter, HTTPException
from ..services.flight_api import FlightAPIService
from ..schemas.trip import FlightSearchRequest, FlightSearchResponse

router = APIRouter(prefix="/flights", tags=["flights"])

flight_service = FlightAPIService()


@router.get("/search/{flight_number}", response_model=FlightSearchResponse)
async def search_flight(flight_number: str):
    """Search for a flight by flight number."""
    result = await flight_service.search_flight(flight_number)
    if not result:
        raise HTTPException(status_code=404, detail="Flight not found")
    return result


@router.post("/search", response_model=FlightSearchResponse)
async def search_flight_advanced(request: FlightSearchRequest):
    """Search for a flight with advanced options."""
    if request.flight_number:
        result = await flight_service.search_flight(request.flight_number, request.date)
        if not result:
            raise HTTPException(status_code=404, detail="Flight not found")
        return result
    else:
        raise HTTPException(
            status_code=400,
            detail="Flight number is required. City-based search coming soon."
        )
