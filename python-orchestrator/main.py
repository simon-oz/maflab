import asyncio
import subprocess
from pathlib import Path
from agent_framework import Executor, WorkflowBuilder, WorkflowContext, handler
from text_processor import extract_keywords

BRIDGE_PROJECT = Path(__file__).parent.parent / "FoundryBridge"

def call_foundry_via_csharp(prompt: str) -> str:
    """
    Delegates LLM I/O to the C# bridge.
    encoding="utf-8" is required to prevent Windows from corrupting French accents.
    """
    result = subprocess.run(
        ["dotnet", "run", "--project", str(BRIDGE_PROJECT), "--no-build"],
        input=prompt,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    return result.stdout.strip()

class SummarizerExecutor(Executor):
    @handler
    async def run(self, text: str, ctx: WorkflowContext[str]) -> None:
        # Run the slow LLM call (via C# bridge) and the local Python keyword
        # extraction concurrently. asyncio.to_thread keeps blocking calls off
        # the event loop so they truly overlap.
        summary_task = asyncio.to_thread(
            call_foundry_via_csharp,
            f"Summarize the following text in one sentence:\n{text}",
        )
        keywords_task = asyncio.to_thread(extract_keywords, text)

        summary, keywords = await asyncio.gather(summary_task, keywords_task)

        combined = f"Summary: {summary}\nKeywords: {', '.join(keywords)}"
        await ctx.send_message(combined)

class TranslatorExecutor(Executor):
    @handler
    async def run(self, text: str, ctx: WorkflowContext[str]) -> None:
        translation = call_foundry_via_csharp(
            f"Translate the following text into French. Output only the translation:\n{text}"
        )
        await ctx.send_message(translation)

async def main() -> None:
    summarizer = SummarizerExecutor(id="summarizer")
    translator = TranslatorExecutor(id="translator")

    workflow = (
        WorkflowBuilder(name="PythonOrchestratedWorkflow", start_executor=summarizer)
        .add_edge(summarizer, translator)
        .build()
    )

    input_text = (
        "Microsoft Agent Framework is a dual-language SDK for building "
        "AI agents in .NET and Python."
    )

    events = await workflow.run(input_text)

    print("=== Python Orchestrator Result ===")

    final_output = None
    for event in events:
        if (
            getattr(event, "type", "") == "executor_completed"
            and getattr(event, "executor_id", "") == "translator"
        ):
            if event.data and isinstance(event.data, list) and len(event.data) > 0:
                final_output = event.data[0]

    print(final_output if final_output else "No output generated.")

if __name__ == "__main__":
    asyncio.run(main())