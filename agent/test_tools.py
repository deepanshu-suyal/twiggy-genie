import asyncio

from agent.tools import genie_tools


async def main():

    print("Available Genie Tools:")

    for tool in genie_tools:
        print("-", tool.name)

    print("\nTesting restaurant search...")

    result = await genie_tools[0].ainvoke({
        "city": "Bengaluru",
        "cuisine": "South Indian"
    })

    print("\nSearch Result:")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())