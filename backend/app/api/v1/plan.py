from fastapi import APIRouter, Depends
import redis.asyncio as aioredis

from app.database.redis import get_redis
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.plan import PlanRequest, PlanResponse
from app.services.planner_service import AGENT_STEPS, PlannerService

router = APIRouter(prefix="/plan", tags=["AI Planning"])


def _svc(redis: aioredis.Redis = Depends(get_redis)) -> PlannerService:
    return PlannerService(redis=redis)


@router.post("", response_model=PlanResponse, summary="Generate a complete AI travel plan")
async def generate_plan(
    request: PlanRequest,
    current_user: User = Depends(get_current_user),
    svc: PlannerService = Depends(_svc),
) -> PlanResponse:
    """
    Submit a natural-language trip request.
    12 AI agents run sequentially to produce a complete travel plan.

    Example request body:
    ```json
    {
      "message": "7-day Japan trip in October, budget ₹2 lakh, love anime and hiking"
    }
    ```
    """
    return await svc.plan_trip(request=request, user_id=str(current_user.id))


@router.get("/agents", summary="List all planning agents and their roles")
async def list_agents() -> dict:
    """Returns metadata about the 12 agents in the pipeline."""
    return {
        "total_agents": len(AGENT_STEPS),
        "pipeline": AGENT_STEPS,
        "descriptions": {
            "planner":     "Parses natural language request into structured trip parameters",
            "destination": "Analyses destination — highlights, best areas, safety, crowd levels",
            "weather":     "Provides forecast, clothing advice, seasonal warnings",
            "flight":      "Estimates flight options and booking tips from India",
            "hotel":       "Recommends hotels/stays matching budget and travel style",
            "activity":    "Suggests activities based on interests and destination",
            "restaurant":  "Picks restaurants matching food preferences and cuisine",
            "budget":      "Creates full cost breakdown with saving tips",
            "visa":        "Provides visa requirements for Indian passport holders",
            "packing":     "Generates a personalised packing checklist",
            "local_guide": "Shares local transport, etiquette, scams, emergency numbers",
            "itinerary":   "Synthesises all agent outputs into a day-by-day travel plan",
        },
    }


@router.get("/history", summary="Get conversation history")
async def get_history(
    trip_id: str | None = None,
    current_user: User = Depends(get_current_user),
    svc: PlannerService = Depends(_svc),
) -> dict:
    history = await svc.get_history(str(current_user.id), trip_id)
    return {"messages": history, "count": len(history)}
