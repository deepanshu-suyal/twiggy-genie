
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage

from agent.graph import genie_graph
from agent.request_context import user_access_token
from app.core.dependencies import get_current_user


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Genie Chat"])

bearer_scheme = HTTPBearer()


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=5000)
    conversation_id: str = Field(min_length=1, max_length=100)


def extract_text(content) -> str:
    """Convert LangChain text or multimodal content blocks to plain text."""

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        parts = []

        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text = block.get("text")

                if text:
                    parts.append(str(text))

        return "\n".join(parts)

    return str(content) if content is not None else ""


@router.post("/")
async def chat(
    payload: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user=Depends(get_current_user),
):
    token = credentials.credentials
    thread_id = f"{current_user.id}:{payload.conversation_id}"

    context_token = user_access_token.set(token)

    try:
        logger.info(
            "Genie chat started. User ID: %s, Conversation ID: %s",
            current_user.id,
            payload.conversation_id,
        )

        result = await genie_graph.ainvoke(
            {
                "messages": [
                    HumanMessage(content=payload.message)
                ]
            },
            config={
                "configurable": {
                    "thread_id": thread_id
                }
            }
        )

        assistant_message = next(
            (
                message
                for message in reversed(result.get("messages", []))
                if message.type == "ai"
            ),
            None,
        )

        answer = extract_text(
            assistant_message.content
            if assistant_message
            else ""
        )

        if not answer:
            answer = "I couldn't generate a response. Please try again."

        logger.info(
            "Genie chat completed successfully. User ID: %s",
            current_user.id,
        )

        return {
            "success": True,
            "conversation_id": payload.conversation_id,
            "response": answer,
            "awaiting_confirmation": result.get(
                "awaiting_confirmation", False
            ),
            "awaiting_high_value_confirmation": result.get(
                "awaiting_high_value_confirmation", False
            ),
            "placed_order_id": result.get("placed_order_id"),
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "GENIE CHAT REQUEST FAILED. User ID: %s",
            current_user.id,
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Genie could not process your message. "
                "Check the FastAPI and MCP server logs."
            ),
        )

    finally:
        user_access_token.reset(context_token)
