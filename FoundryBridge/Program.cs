using Azure.AI.OpenAI;
using Azure;
using Microsoft.Extensions.AI;
using System.ClientModel;

// Read environment variables
var endpoint = Environment.GetEnvironmentVariable("FOUNDRY_ENDPOINT")
    ?? throw new InvalidOperationException("FOUNDRY_ENDPOINT is required.");
var model = Environment.GetEnvironmentVariable("FOUNDRY_MODEL") 
    ?? throw new InvalidOperationException("FOUNDRY_MODEL is required.");
var apiKey = Environment.GetEnvironmentVariable("FOUNDRY_API_KEY")
    ?? throw new InvalidOperationException("FOUNDRY_API_KEY is required.");

// Authenticate using the API Key
var azureClient = new AzureOpenAIClient(
    new Uri(endpoint),
    new AzureKeyCredential(apiKey));

// Get an IChatClient for the specific model deployment
IChatClient chatClient = azureClient.GetChatClient(model).AsIChatClient();

// Read prompt from stdin
var prompt = await Console.In.ReadToEndAsync();
if (string.IsNullOrWhiteSpace(prompt)) return 1;

// Execute the call
var response = await chatClient.GetResponseAsync(prompt);
Console.WriteLine(response.Text);
return 0;