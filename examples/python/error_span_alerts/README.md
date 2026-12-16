# error_span_alerts

**Author: Sandeep Belgavi**

Companion to the guide *Claude Code 2.1.346 Marks Failed Turns as Errors: Rebaseline Error-Span Alerts* on
aicassindra.com (https://aicassindra.com/blogs/observability/claude_code_2_1_346_error_status_spans.html) and to the
lab *Error span alerts across a telemetry upgrade*
(https://aicassindra.com/labs/observability/error_span_alert_rebaseline.html).

`span_alert_model.py` is a synthetic hourly model of what happens to error-span alerts when a release starts
marking failed agent turns with error status. It compares three rules: a static baseline, a rolling baseline and
separate series per `error.type` where a new series learns before it can alert.

The workload numbers are invented. As an assumption of the model, not a description of any product, failed turns do
not carry error status before the upgrade and do after it; API errors carry it throughout. No telemetry is read and
no product span names or attributes are reproduced.

It is a line-for-line port of the lab's JavaScript model. The two were compared over 5,184 input combinations with
no differences.

Files: span_alert_model.py, test_span_alert_model.py, recorded_output.txt, expected_output.json, requirements.txt,
.env.example.

## Prerequisites

Python 3.10 or newer, standard library only. Recorded with Python 3.13.5 on Windows 11. No credentials, network
or telemetry backend are used; `.env.example` is empty on purpose.

## Run

```
python span_alert_model.py
python span_alert_model.py --json
python -m unittest -v
```

## Expected results

Defaults: 2,000 turns an hour, 30 failed and 5 API errors per 1,000, 48 hours, upgrade at hour 24, alerts at 50
percent above a 6 hour baseline, an incident at hour 36 for 3 hours adding 30 failed turns per 1,000. A normal hour
has 10 error spans before the upgrade and 70 after.

```
static                           false_alerts     fired 24-48                false 22  detected 36
rolling                          false_alerts     fired 24,25,26,27,36,37    false  4  detected 36
bytype                           incident_caught  fired 36,37                false  0  detected 36
static_no_incident               false_alerts     fired 24-48                false 25  detected -
bytype_no_incident               quiet            fired none                 false  0  detected -
static_no_upgrade                incident_missed  fired none                 false  0  detected -
rolling_12h_incident             false_alerts     fired 24,25,26,27,34,35    false  4  detected 34
bytype_incident_while_learning   incident_missed  fired none                 false  0  detected -
bytype_learning_2h_window        incident_caught  fired 26                   false  0  detected 26
```

## Tests

Nine tests, all passing on Python 3.13.5: each rule on the default, no incident, no upgrade, the learning-window
blind spot and its fix with a shorter window, the upgrade changing the count by exactly the failed turns, equality
with `expected_output.json`, and input validation.

## Limitations

- Counts are deterministic hourly means with no noise; real alert rules add minimum counts, burn rates, pending
  periods and seasonality.
- Which spans carried error status before an upgrade depends on the product and version you run. Measure it in your
  own telemetry before relying on the model's assumption.
- One incident shape (extra failed turns) is modelled. Incidents that raise API errors behave differently under the
  per-type rule.
