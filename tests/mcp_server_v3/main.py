import asyncio
import warnings
from llm import setup_settings
from query import get_agentic_researcher

# Suppress deprecation and Pydantic warnings from third-party libraries
warnings.filterwarnings("ignore", category=DeprecationWarning)
warnings.filterwarnings("ignore", message=".*Pydantic.*")


async def main():
    # 1. Initialize Llama model settings
    setup_settings()

    # 2. Get our agent
    research_agent = await get_agentic_researcher()

    # 3. Run the agent properly within the async loop
    # We ask for something that triggers the new crawler tools
    response = await research_agent.run(
        user_msg="Can you find the latest O-RAN WG3 specifications (maximum 2 files) and summarize them?"
    )

    print("\nFinal Result:", response)


if __name__ == "__main__":
    # This acts as the "Engine Starter" for the async code
    asyncio.run(main())
