import json
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import azure.functions as func

import function_app


class EventsAllTests(unittest.TestCase):
    def setUp(self):
        self.counter_patch = patch.object(function_app, "request_counter", 0)
        self.counter_patch.start()
        self.addCleanup(self.counter_patch.stop)
        self.request = func.HttpRequest(
            method="GET",
            url="http://localhost:7071/events/all",
            body=b"",
        )

    def response(self):
        return function_app.events_all(self.request)

    def test_even_requests_return_503_and_odd_requests_succeed(self):
        with patch.object(function_app.random, "randint", return_value=2) as randint:
            first = self.response()
            second = self.response()
            third = self.response()
            fourth = self.response()

        self.assertEqual([first.status_code, second.status_code, third.status_code, fourth.status_code],
                         [200, 503, 200, 503])
        self.assertEqual(second.mimetype, "application/json")
        self.assertEqual(json.loads(second.get_body()), {"error": "Service Unavailable"})
        self.assertEqual(json.loads(fourth.get_body()), {"error": "Service Unavailable"})
        self.assertEqual(json.loads(first.get_body())["AdditionalContext"]["CounterValue"], 2)
        self.assertEqual(json.loads(third.get_body())["AdditionalContext"]["CounterValue"], 2)
        self.assertEqual(randint.call_count, 6)

    def test_get_route_and_response(self):
        function = function_app.app.get_functions()[0]
        self.assertIsNotNone(function.get_user_function())
        trigger = function.get_trigger()
        self.assertEqual(trigger.get_dict_repr()["route"], "events/all")
        self.assertEqual(trigger.get_dict_repr()["methods"], [func.HttpMethod.GET])
        self.assertEqual(trigger.get_dict_repr()["authLevel"], func.AuthLevel.ANONYMOUS)

        before = datetime.now(timezone.utc)
        response = self.response()
        after = datetime.now(timezone.utc)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "application/json")
        event = json.loads(response.get_body())
        self.assertEqual(set(event), {"Time", "Computer", "AdditionalContext"})
        self.assertRegex(event["Time"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z$")
        timestamp = datetime.fromisoformat(event["Time"].replace("Z", "+00:00"))
        self.assertEqual(timestamp.utcoffset(), timedelta(0))
        self.assertLessEqual(before, timestamp)
        self.assertLessEqual(timestamp, after)
        self.assertIsInstance(event["Computer"], str)
        self.assertTrue(0 < len(event["Computer"]) <= 20)
        context = event["AdditionalContext"]
        self.assertEqual(
            set(context), {"InstanceName", "TimeZone", "Level", "CounterName", "CounterValue"}
        )
        self.assertIn(context["InstanceName"], function_app.INSTANCE_NAMES)
        self.assertIn(context["TimeZone"], function_app.TIME_ZONES)
        self.assertIs(type(context["Level"]), int)
        self.assertTrue(1 <= context["Level"] <= 5)
        self.assertRegex(context["CounterName"], r"^AppMetric\d+$")
        self.assertTrue(1 <= int(context["CounterName"].removeprefix("AppMetric")) <= 100)
        self.assertIs(type(context["CounterValue"]), int)
        self.assertTrue(1 <= context["CounterValue"] <= 500)

    def test_inclusive_random_ranges(self):
        with patch.object(function_app.random, "randint", side_effect=[1, 1, 1, 5, 100, 500]) as randint:
            lower = json.loads(self.response().get_body())["AdditionalContext"]
            self.assertEqual(self.response().status_code, 503)
            upper = json.loads(self.response().get_body())["AdditionalContext"]

        self.assertEqual(lower["Level"], 1)
        self.assertEqual(lower["CounterName"], "AppMetric1")
        self.assertEqual(lower["CounterValue"], 1)
        self.assertEqual(upper["Level"], 5)
        self.assertEqual(upper["CounterName"], "AppMetric100")
        self.assertEqual(upper["CounterValue"], 500)
        self.assertEqual(
            [call.args for call in randint.call_args_list],
            [(1, 5), (1, 100), (1, 500), (1, 5), (1, 100), (1, 500)],
        )

    def test_random_fields_change_between_requests(self):
        with (
            patch.object(function_app.random, "choices", side_effect=[list("aaaaaaaa"), list("bbbbbbbb")]),
            patch.object(function_app.random, "choice", side_effect=[
                function_app.INSTANCE_NAMES[0], function_app.TIME_ZONES[0],
                function_app.INSTANCE_NAMES[-1], function_app.TIME_ZONES[-1],
            ]),
        ):
            first = json.loads(self.response().get_body())
            self.assertEqual(self.response().status_code, 503)
            second = json.loads(self.response().get_body())

        self.assertNotEqual(first["Computer"], second["Computer"])
        self.assertNotEqual(first["AdditionalContext"]["InstanceName"], second["AdditionalContext"]["InstanceName"])
        self.assertNotEqual(first["AdditionalContext"]["TimeZone"], second["AdditionalContext"]["TimeZone"])


if __name__ == "__main__":
    unittest.main()
