import asyncio
from agent.agent import app
from google.adk.runners import InMemoryRunner
from google.genai import types

async def main():
    print("=" * 70)
    print("Welcome to the Competitor Pricing & Market Analyst Multi-Agent Playground!")
    print("=" * 70)
    print("This playground executes the sequential workflow pipeline:")
    print("  User Request -> Data Collector -> Data Analyst -> Compliance Auditor")
    print("=" * 70)
    
    # Initialize the ADK InMemoryRunner with our app
    runner = InMemoryRunner(app=app)
    session = await runner.session_service.create_session(
        app_name="analysis-agent",
        user_id="local_user"
    )
    
    print("\nPlayground ready. Type 'exit' or 'quit' to stop.")
    while True:
        try:
            user_input = input("\nUser Request > ")
            if user_input.strip().lower() in ["exit", "quit"]:
                print("Exiting playground. Goodbye!")
                break
            if not user_input.strip():
                continue
                
            print("\n--- Executing Workflow Pipeline ---")
            
            # Run the message through the app runner
            async for event in runner.run_async(
                user_id="local_user",
                session_id=session.id,
                new_message=types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=user_input)]
                )
            ):
                if event.content:
                    for part in event.content.parts:
                        if part.text:
                            print(part.text, end="")
            print("\n-----------------------------------")
            
        except KeyboardInterrupt:
            print("\nExiting playground.")
            break
        except Exception as e:
            print(f"\n[Error] Pipeline execution failed: {e}")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"Startup error: {e}")
