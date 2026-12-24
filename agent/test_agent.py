
import asyncio

from langchain_core.messages import HumanMessage

from agent.graph import genie_graph


async def main():

    config = {
        "configurable": {
            "thread_id": "twiggy-test-001"
        }
    }

    print("\nWelcome to Twiggy Genie!")

    while True:

        user_input = input("\nYou: ").strip()

        if user_input.lower() in ["exit", "quit"]:
            print("Goodbye!")
            break

        if not user_input:
            continue

        result = await genie_graph.ainvoke(
            {
                "messages": [
                    HumanMessage(content=user_input)
                ]
            },
            config=config
        )

        response = result["messages"][-1]

        print("\nTwiggy Genie:")

        if isinstance(response.content, str):
            print(response.content)
        else:
            print(response.content)


if __name__ == "__main__":
    asyncio.run(main())
