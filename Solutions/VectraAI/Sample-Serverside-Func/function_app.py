import json
import random
import string
from datetime import datetime, timezone
from threading import Lock

import azure.functions as func


app = func.FunctionApp()
request_counter = 0
request_counter_lock = Lock()

INSTANCE_NAMES = ("Alex", "Jordan", "Morgan", "Riley", "Taylor", "Casey", "Sam", "Avery")
TIME_ZONES = (
    "America/Los_Angeles",
    "America/New_York",
    "Europe/London",
    "Europe/Paris",
    "Asia/Tokyo",
    "Australia/Sydney",
)


@app.route(route="events/all", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def events_all(req: func.HttpRequest) -> func.HttpResponse:
    global request_counter
    with request_counter_lock:
        request_counter += 1
        current_count = request_counter

    if current_count % 2 == 0:
        return func.HttpResponse(
            json.dumps({"error": "Service Unavailable"}),
            status_code=503,
            mimetype="application/json",
        )

    computer = "Computer" + "".join(random.choices(string.ascii_letters + string.digits, k=8))
    event = {
        "Time": datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z"),
        "Computer": computer,
        "AdditionalContext": {
            "InstanceName": random.choice(INSTANCE_NAMES),
            "TimeZone": random.choice(TIME_ZONES),
            "Level": random.randint(1, 5),
            "CounterName": f"AppMetric{random.randint(1, 100)}",
            "CounterValue": random.randint(1, 500),
        },
    }
    return func.HttpResponse(json.dumps(event), status_code=200, mimetype="application/json")
