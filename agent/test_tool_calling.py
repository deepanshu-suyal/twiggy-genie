
import asyncio

from langchain_core.tools import tool
from agent.config import llm


@tool
def search_restaurants(city: str):
    """Search restaurants in a given city."""
    return f"Found restaurants in {city}: Chaat Hub and Dosa Junction."


async def main():

    model_with_tools = llm.bind_tools([
        search_restaurants
    ])

    response = await model_with_tools.ainvoke(
        "Find restaurants in Bengaluru."
    )

    print("\nModel response:")
    print(response.content)

    print("\nTool calls:")
    print(response.tool_calls)


if __name__ == "__main__":
    asyncio.run(main())
