import asyncio
import os
from agentguard import AsyncAgentGuard

async def main():
    async with AsyncAgentGuard("http://127.0.0.1:8000", os.environ["GATEWAY_API_KEY"]) as client:
        print(await client.spend("agent", "agent_coder"))

if __name__ == "__main__":
    asyncio.run(main())
