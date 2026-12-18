
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.security import get_current_user
from app.models.users import User

from app.services.web_search_services import search_web
from app.services.qa_services import generate_web_answer_stream
from app.services.rate_limit_service import enforce_rate_limit


router = APIRouter(prefix="/web", tags=["Web Search"])


class WebSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=300)


            
@router.post("/search")
def web_search_api(
    data: WebSearchRequest,
    current_user: User = Depends(get_current_user)
):

                                                 
    enforce_rate_limit(
        user_id=current_user.id,
        action="web_search",
        limit=10,
        window_seconds=60
    )

                            
    try:
        results = search_web(data.query)

    except Exception as e:
        print("TAVILY ERROR:", repr(e))

        raise HTTPException(
            status_code=502,
            detail="Web search service unavailable"
        )

                             
    if not results:
        raise HTTPException(
            status_code=404,
            detail="No search results found"
        )

                                  
    return StreamingResponse(
        generate_web_answer_stream(data.query, results),
        media_type="text/plain"
    )
