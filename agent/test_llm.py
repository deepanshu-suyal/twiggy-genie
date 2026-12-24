import asyncio

from agent.config import llm


async def main():
    response = await llm.ainvoke(
        "You are Twiggy Genie. Introduce yourself in one sentence."
    )

    print(response.content)


if __name__ == "__main__":
    asyncio.run(main())