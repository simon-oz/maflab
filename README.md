### Step 0: Prerequisites

#### Optional for the API-key path used in this lab.
#### Needed only if you use Azure CLI / Entra ID commands.
az login
account: my.name@company.com


PS C:\Users\nlpidu2> az login
Select the account you want to log in with. For more information about login with Azure CLI, see https://go.microsoft.com/fwlink/?linkid=2271136

Retrieving tenants and subscriptions for the selection...

[Tenant and subscription selection]

No     Subscription name      Subscription ID                       Tenant
-----  ---------------------  ------------------------------------  -----------------
[1] *  projectai  aabbcc  CompanyName

The default is marked with an *; the default tenant is 'OFFICIAL' and subscription is '-projectai' (aabbcc).

Select a subscription and tenant (Type a number or Enter for no changes):

Tenant: GovTEAMS OFFICIAL
Subscription: sub-opr-ato-projectai (aabbcc)

[Announcements]
With the new Azure CLI login experience, select the subscription to use more easily. Learn more about it and its configuration at https://go.microsoft.com/fwlink/?linkid=2271236

If you encounter any problem, please open an issue at https://aka.ms/azclibug

[Warning] The login output has been updated. Please be aware that it no longer displays the full list of available subscriptions by default.

Then, do the following:
PS C:\Users\nlpidu2> az ml workspace list -o table
Preview version of extension is disabled by default for extension installation, enabled for modules without stable versions.
Please run 'az config set extension.dynamic_install_allow_preview=true or false' to config it specifically.
The command requires the extension ml. Do you want to install it now? The command will continue to run after the extension is installed. (Y/n): Y
Run 'az config set extension.use_dynamic_install=yes_without_prompt' to allow installing extensions without prompt.
Name                               Location       Description
---------------------------------  -------------  -------------
du           australiaeast
foundry      australiaeast
foundryocr  australiaeast


### Step 1: Create the Project Folders

mkdir maflab
cd maflab
mkdir FoundryBridge, CSharpOrchestrator, python-orchestrator

Set project endpoint and Foundry model.
Check if it's been set up:

echo $env:FOUNDRY_ENDPOINT
#### returns nothing, so set the following:

#### IMPORTANT:
#### FOUNDRY_ENDPOINT must be the resource root, NOT /openai/v1.
#### AzureOpenAIClient appends its own paths; adding /openai/v1 causes HTTP 404.
$env:FOUNDRY_ENDPOINT="https://xxx.services.ai.azure.com"
$env:FOUNDRY_MODEL="gpt-6-luna"
$env:FOUNDRY_API_KEY="xxx"

Check the settings:

PS D:\pyworkspace\maflab> echo $env:FOUNDRY_ENDPOINT
https://xxx.services.ai.azure.com

PS D:\pyworkspace\maflab> echo $env:FOUNDRY_MODEL
gpt-6-luna

Or create an env.ps1 file with the following three lines:

$env:FOUNDRY_ENDPOINT="xxx.services.ai.azure.com"
$env:FOUNDRY_MODEL="gpt-6-luna"
$env:FOUNDRY_API_KEY="xxx"

Then, each time you start a new terminal, use the following to enable the environment variables:

cd D:\pyworkspace\maflab
. .\env.ps1

Then run the following command:

cd FoundryBridge
dotnet new console

PS D:\pyworkspace\maflab\FoundryBridge> dotnet new console
The template "Console App" was created successfully.

Processing post-creation actions...
Restoring D:\pyworkspace\maflab\FoundryBridge\FoundryBridge.csproj:
  Determining projects to restore...
  Restored D:\pyworkspace\maflab\FoundryBridge\FoundryBridge.csproj (in 55 ms).
Restore succeeded.

Then run the following one by one:

dotnet add package Azure.AI.OpenAI
dotnet add package Microsoft.Extensions.AI
dotnet add package Microsoft.Extensions.AI.OpenAI

Replace Program.cs with the FoundryBridge version from README.md.

Build it and test it directly from the terminal:

dotnet build
"Hello! What is the capital of France?" | dotnet run --no-build


### Step 3: Create the C# Orchestrator

#### 3.1 Create the Project and Add the Correct Packages

#### Navigate to the CSharpOrchestrator folder from the lab root
cd ..\CSharpOrchestrator

#### Create a new console project (skip if the project already exists)
dotnet new console --force

#### Add the necessary package for workflows
dotnet add package Microsoft.Agents.AI --prerelease

#### Add the workflow package
dotnet add package Microsoft.Agents.AI.Workflows --prerelease

#### Add the Azure clients for API-key authentication
dotnet add package Azure.AI.OpenAI
dotnet add package Microsoft.Extensions.AI
dotnet add package Microsoft.Extensions.AI.OpenAI

#### 3.2 Replace Program.cs with the Corrected Code

Paste the C# orchestrator code from README.md into:
D:\pyworkspace\maflab\CSharpOrchestrator\Program.cs

#### 3.3 Build and Run the Orchestrator

dotnet build
dotnet run


### Step 4: Create the Python Orchestrator

The Python side orchestrates via MAF but offloads all LLM calls to the C# bridge.

cd ..\python-orchestrator
python -m venv .venv
.\.venv\Scripts\Activate.ps1

#### Install MAF
pip install agent-framework

#### Create main.py from README.md
#### Also create text_processor.py from README.md
#### (needed for the C# -> Python keyword extraction demo)

#### Run
cd ..\FoundryBridge
dotnet build
cd ..\python-orchestrator
python main.py
