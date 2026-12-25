import hashlib

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage

from agent.graph import genie_graph
from agent.request_context import user_access_token


router = APIRouter(prefix="/chat", tags=["Genie Chat"])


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
    authorization: str | None = Header(default=None),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Bearer token is required.")

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")

    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    thread_id = f"{token_hash}:{payload.conversation_id}"
    context_token = user_access_token.set(token)

    try:
        result = await genie_graph.ainvoke(
            {"messages": [HumanMessage(content=payload.message)]},
            config={"configurable": {"thread_id": thread_id}}
        )

        assistant_message = next(
            (message for message in reversed(result.get("messages", []))
             if message.type == "ai"),
            None,
        )
        answer = extract_text(assistant_message.content if assistant_message else "")


        if not answer:
            answer = "I couldn't generate a response. Please try again."

        return {
            "success": True,
            "conversation_id": payload.conversation_id,
            "response": answer,
            "awaiting_confirmation": result.get("awaiting_confirmation", False),
            "awaiting_high_value_confirmation": result.get("awaiting_high_value_confirmation", False),
            "placed_order_id": result.get("placed_order_id"),
        }

    except HTTPException:
        raise
    except Exception:
        # Keep internal exception details and credentials out of API responses.
        raise HTTPException(
            status_code=500,
            detail="Genie could not process your message. Check the FastAPI and MCP server logs.",
        )
    finally:
        user_access_token.reset(context_token)