"""
Benchmark for the MAF lab.

Measures:
  1. Latency of a single LLM call through the C# FoundryBridge.
  2. Concurrency benefit: two independent LLM tasks, sequential vs concurrent.
  3. Pipeline: Summarizer || Keywords -> Translator, sequential vs concurrent.
  4. Scalability: N concurrent pipeline requests.
  5. Robustness: timeout and exception handling.

Run from python-orchestrator/ with the venv Python:
    .\\.venv\\Scripts\\python.exe benchmark.py

Optional environment variables:
    BENCH_RUNS=2          number of runs per measurement
    BENCH_CONCURRENCY=2   number of concurrent pipeline requests
"""

import asyncio
import os
import statistics
import sys
import time

# Reuse the existing lab components instead of re-implementing them.
from main import BRIDGE_PROJECT, call_foundry_via_csharp
from text_processor import extract_keywords

RUNS = int(os.environ.get("BENCH_RUNS", "2"))
CONCURRENT_REQUESTS = int(os.environ.get("BENCH_CONCURRENCY", "2"))

INPUT_TEXT = (
    "Microsoft Agent Framework is a dual-language SDK for building "
    "AI agents in .NET and Python."
)

# ---------------------------------------------------------------------------
# Pre-flight checks
# ---------------------------------------------------------------------------
def preflight() -> bool:
    ok = True

    missing = [
        v for v in ("FOUNDRY_ENDPOINT", "FOUNDRY_MODEL", "FOUNDRY_API_KEY")
        if not os.environ.get(v)
    ]
    if missing:
        print(f"[preflight] Missing env vars: {', '.join(missing)}")
        print("[preflight] In PowerShell:  . ..\\env.ps1")
        ok = False

    bridge_dll = BRIDGE_PROJECT / "bin" / "Debug" / "net8.0" / "FoundryBridge.dll"
    if not bridge_dll.exists():
        print(f"[preflight] FoundryBridge not built: {bridge_dll}")
        print("[preflight] Run:  dotnet build  in FoundryBridge/")
        ok = False

    return ok


# ---------------------------------------------------------------------------
# LLM task helpers (each is one call to the C# bridge)
# ---------------------------------------------------------------------------
def llm_summarize(text: str) -> str:
    return call_foundry_via_csharp(
        f"Summarize the following text in one sentence:\n{text}"
    )


def llm_sentiment(text: str) -> str:
    return call_foundry_via_csharp(
        f"What is the sentiment of the following text? "
        f"Answer with one word (positive/neutral/negative):\n{text}"
    )


def llm_translate(text: str) -> str:
    return call_foundry_via_csharp(
        f"Translate the following text into French. "
        f"Output only the translation:\n{text}"
    )


# ---------------------------------------------------------------------------
# Async task variants
# ---------------------------------------------------------------------------
async def one_llm_call() -> str:
    return await asyncio.to_thread(llm_summarize, INPUT_TEXT)


async def two_llms_sequential() -> tuple[str, str]:
    a = await asyncio.to_thread(llm_summarize, INPUT_TEXT)
    b = await asyncio.to_thread(llm_sentiment, INPUT_TEXT)
    return a, b


async def two_llms_concurrent() -> tuple[str, str]:
    a_task = asyncio.to_thread(llm_summarize, INPUT_TEXT)
    b_task = asyncio.to_thread(llm_sentiment, INPUT_TEXT)
    return await asyncio.gather(a_task, b_task)


async def pipeline_sequential() -> str:
    """LLM summarizer, then Python keywords, then LLM translator."""
    summary = await asyncio.to_thread(llm_summarize, INPUT_TEXT)
    _keywords = extract_keywords(INPUT_TEXT)
    translation = await asyncio.to_thread(llm_translate, summary)
    return translation


async def pipeline_concurrent() -> str:
    """LLM summarizer and Python keywords concurrently, then LLM translator."""
    summary_task = asyncio.to_thread(llm_summarize, INPUT_TEXT)
    keywords_task = asyncio.to_thread(extract_keywords, INPUT_TEXT)
    summary, _keywords = await asyncio.gather(summary_task, keywords_task)
    translation = await asyncio.to_thread(llm_translate, summary)
    return translation


# ---------------------------------------------------------------------------
# Measurement helpers
# ---------------------------------------------------------------------------
async def measure(label: str, coro_factory, runs: int) -> float | None:
    times: list[float] = []
    for i in range(runs):
        t0 = time.perf_counter()
        try:
            await coro_factory()
        except Exception as exc:  # noqa: BLE001 - report and continue
            print(f"  [{label}] run {i + 1} failed: {exc}")
            continue
        times.append(time.perf_counter() - t0)

    if not times:
        print(f"{label}: no successful runs")
        return None

    avg = statistics.mean(times)
    print(
        f"{label}: avg={avg:.2f}s over {len(times)} run(s) "
        f"(min={min(times):.2f}s, max={max(times):.2f}s)"
    )
    return avg


# ---------------------------------------------------------------------------
# Robustness checks
# ---------------------------------------------------------------------------
async def robustness_checks() -> None:
    print("\n=== Robustness ===")

    # 1. Timeout handling
    try:
        await asyncio.wait_for(asyncio.sleep(2), timeout=0.2)
        print("Timeout test: UNEXPECTED success")
    except asyncio.TimeoutError:
        print("Timeout test: TimeoutError handled gracefully")

    # 2. Exception handling
    async def failing_task() -> None:
        raise RuntimeError("simulated agent failure")

    try:
        await failing_task()
    except RuntimeError as exc:
        print(f"Exception test: handled '{exc}'")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
async def main() -> None:
    if not preflight():
        sys.exit(1)

    print(f"Runs per measurement: {RUNS}")
    print(f"Concurrent pipeline requests: {CONCURRENT_REQUESTS}")
    print()

    print("=== Latency ===")
    await measure("Single LLM call", one_llm_call, RUNS)

    print("\n=== Concurrency benefit (two independent LLM tasks) ===")
    seq = await measure("Sequential (summarize then sentiment)", two_llms_sequential, RUNS)
    con = await measure("Concurrent (summarize || sentiment)", two_llms_concurrent, RUNS)
    if seq and con:
        print(f"Speedup: {seq / con:.2f}x")

    print("\n=== Pipeline (Summarizer || Keywords -> Translator) ===")
    await measure("Pipeline sequential", pipeline_sequential, RUNS)
    await measure("Pipeline concurrent", pipeline_concurrent, RUNS)

    print("\n=== Scalability ===")
    t0 = time.perf_counter()
    await asyncio.gather(
        *(pipeline_concurrent() for _ in range(CONCURRENT_REQUESTS))
    )
    total = time.perf_counter() - t0
    print(
        f"{CONCURRENT_REQUESTS} concurrent pipeline requests: "
        f"{total:.2f}s total, {total / CONCURRENT_REQUESTS:.2f}s/request effective"
    )

    await robustness_checks()

    print("\n=== Benchmark complete ===")


if __name__ == "__main__":
    asyncio.run(main())