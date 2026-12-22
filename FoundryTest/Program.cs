#pragma warning disable AAIP002
using Azure.AI.Projects;
using Azure.AI.Extensions.OpenAI;
using Azure.Identity;
using OpenAI.Responses;

var endpoint = Environment.GetEnvironmentVariable("FOUNDRY_PROJECT_ENDPOINT")
    ?? throw new InvalidOperationException("FOUNDRY_PROJECT_ENDPOINT is required.");
var model = Environment.GetEnvironmentVariable("FOUNDRY_MODEL") ?? "gpt-4o-mini";

Console.WriteLine($"Endpoint: {endpoint}");
Console.WriteLine($"Model:    {model}");

var projectClient = new AIProjectClient(
    new Uri(endpoint),
    new DefaultAzureCredential());

ProjectOpenAIClient oaiClient = projectClient.ProjectOpenAIClient;

ProjectResponsesClient responseClient =
    oaiClient.GetProjectResponsesClientForModel(model);

// CreateResponseAsync returns ClientResult<ResponseResult>.
// Call GetOutputText() on .Value, not on the ClientResult wrapper.
var response = await responseClient.CreateResponseAsync(
    "What is the largest city in France? Answer in one short sentence.");

var text = response.Value.GetOutputText();

Console.WriteLine("=== Raw Foundry Response ===");
Console.WriteLine(string.IsNullOrWhiteSpace(text)
    ? "<EMPTY RESPONSE>"
    : text);