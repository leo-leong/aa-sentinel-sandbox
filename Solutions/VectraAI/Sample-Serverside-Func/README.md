# Sample server-side Function App

This Python Azure Functions project generates sample event data for `GET /events/all`.
It does not require authentication or persist any data.

## Run locally

Install Python 3.11 or later and Azure Functions Core Tools v4. From this directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item local.settings.json.example local.settings.json
func start
```

Start Azurite if the Functions host requires local storage. Call
`http://localhost:7071/events/all`. Each worker process starts a request counter
at zero: odd-numbered requests return a new event (HTTP 200), and even-numbered
requests return HTTP 503 with `{"error":"Service Unavailable"}`. The counter is
not shared across workers or restarts. The default Azure Functions `/api` prefix
is disabled to expose the requested path.

Run the tests with `python -m unittest discover -s tests`.
