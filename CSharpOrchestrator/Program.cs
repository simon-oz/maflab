using Azure.AI.OpenAI;
using Azure;
using Microsoft.Agents.AI;
using Microsoft.Agents.AI.Workflows;
using Microsoft.Extensions.AI;
using System.Diagnostics;
using System.Text.Json;

// 1. Load Environment Variables
var endpoint = Environment.GetEnvironmentVariable("FOUNDRY_ENDPOINT")
    ?? throw new InvalidOperationException("FOUNDRY_ENDPOINT is required.");
var model = Environment.GetEnvironmentVariable("FOUNDRY_MODEL")
    ?? throw new InvalidOperationException("FOUNDRY_MODEL is required.");
var apiKey = Environment.GetEnvironmentVariable("FOUNDRY_API_KEY")
    ?? throw new InvalidOperationException("FOUNDRY_API_KEY is required.");

// 2. Setup API Key Client
var azureClient = new AzureOpenAIClient(new Uri(endpoint), new AzureKeyCredential(apiKey));
IChatClient chatClient = azureClient.GetChatClient(model).AsIChatClient();

// 3. Create Agents using ChatClientAgent
AIAgent summarizer = chatClient.AsAIAgent(
    name: "Summarizer",
    instructions: "Summarize the user's input in one sentence.");

AIAgent translator = chatClient.AsAIAgent(
    name: "Translator",
    instructions: "Translate the input into French. Output only the translation.");

// 4. Build Sequential Workflow
var workflow = AgentWorkflowBuilder.BuildSequential(new AIAgent[] { summarizer, translator });

var inputMessages = new List<ChatMessage>
{
    new(ChatRole.User, "Microsoft Agent Framework is a dual-language SDK for building AI agents in .NET and Python.")
};

// 5. Execute with Streaming (Required for TurnToken handshake)
await using var run = await InProcessExecution.RunStreamingAsync(workflow, inputMessages);
await run.TrySendMessageAsync(new TurnToken(emitEvents: true));

Console.WriteLine("=== C# Orchestrator Result ===");

string aggregatedText = string.Empty;
string? currentAuthor = null;

await foreach (var evt in run.WatchStreamAsync())
{
    // Catch streaming updates
    if (evt is AgentResponseUpdateEvent updateEvt)
    {
        var author = updateEvt.Update?.AuthorName;

        // Add a newline and header when the active agent changes
        if (!string.IsNullOrEmpty(author) && author != currentAuthor)
        {
            if (currentAuthor != null)
            {
                aggregatedText += Environment.NewLine;
            }

            aggregatedText += $"[{author}]: ";
            currentAuthor = author;
        }

        aggregatedText += updateEvt.Update?.Text ?? string.Empty;
    }
    // Fallback for final output
    else if (evt is WorkflowOutputEvent outputEvt && outputEvt.Data is List<ChatMessage> conversation)
    {
        var lastAssistant = conversation.LastOrDefault(m => m.Role == ChatRole.Assistant);
        if (lastAssistant is not null && string.IsNullOrEmpty(aggregatedText))
        {
            aggregatedText = lastAssistant.Text;
        }
    }
}

var finalOutput = string.IsNullOrEmpty(aggregatedText)
    ? "No output generated."
    : aggregatedText;

Console.WriteLine(finalOutput);

// Demonstrate C# -> Python interop:
// C# sends the final text to python-orchestrator/text_processor.py via stdin
// and reads JSON keywords from stdout.
if (!string.IsNullOrEmpty(aggregatedText))
{
    var keywords = await ExtractKeywordsViaPython(aggregatedText);
    Console.WriteLine($"Keywords (via Python): {string.Join(", ", keywords)}");
}

static async Task<string[]> ExtractKeywordsViaPython(string text)
{
    // CSharpOrchestrator/bin/Debug/net8.0 -> up four levels to maflab
    var labRoot = Path.GetFullPath(
        Path.Combine(AppContext.BaseDirectory, "..", "..", "..", ".."));

    var pythonExe = Path.Combine(
        labRoot, "python-orchestrator", ".venv", "Scripts", "python.exe");
    var script = Path.Combine(
        labRoot, "python-orchestrator", "text_processor.py");

    if (!File.Exists(pythonExe))
        throw new FileNotFoundException($"Python executable not found: {pythonExe}");

    if (!File.Exists(script))
        throw new FileNotFoundException($"Python script not found: {script}");

    var psi = new ProcessStartInfo
    {
        FileName = pythonExe,
        Arguments = $"\"{script}\"",
        RedirectStandardInput = true,
        RedirectStandardOutput = true,
        RedirectStandardError = true,
        UseShellExecute = false,
        CreateNoWindow = true
    };

    using var proc = Process.Start(psi)
        ?? throw new InvalidOperationException("Failed to start Python process.");

    await proc.StandardInput.WriteAsync(text);
    proc.StandardInput.Close();

    var stdout = await proc.StandardOutput.ReadToEndAsync();
    var stderr = await proc.StandardError.ReadToEndAsync();
    await proc.WaitForExitAsync();

    if (proc.ExitCode != 0)
        throw new InvalidOperationException($"Python failed: {stderr}");

    using var doc = JsonDocument.Parse(stdout);
    return doc.RootElement
        .GetProperty("keywords")
        .EnumerateArray()
        .Select(e => e.GetString() ?? string.Empty)
        .ToArray();
}