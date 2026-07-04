import asyncio
from agent.agent import app
from google.adk.runners import InMemoryRunner
from google.genai import types

async def run_flagging_test():
    print("Initializing ADK Runner...")
    runner = InMemoryRunner(app=app)
    
    session = await runner.session_service.create_session(
        app_name="agent",
        user_id="test_runner"
    )
    
    prompt = "Run the pricing analysis workflow on pricing_data.csv and summarize the results."
    print(f"Sending Prompt: '{prompt}'\n")
    print("--- Pipeline Execution Output ---")
    
    async for event in runner.run_async(
        user_id="test_runner",
        session_id=session.id,
        new_message=types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)]
        )
    ):
        if event.content:
            for part in event.content.parts:
                if part.text:
                    print(part.text, end="")
    print("\n---------------------------------")

if __name__ == "__main__":
    asyncio.run(run_flagging_test())
