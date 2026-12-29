# Trace factors and recurrence routing

[The driver](../../measure_trace_routing.py) and [one development run](development.json) cover the published recurrence panels, short prefixes and both trace probes. The driver requires the MCP and research Python dependencies, `ENCABULATOR_NATIVE` pointing to the release MCP bridge and `ACC_BIN` pointing to the accumulation worker.

```sh
python -IB verification/measure_trace_routing.py > current.json
```

The three panels from [the earlier timing comparison](../alpha9/RESULTS.md#recurrence-and-request-timing) use 32 observations and recorded or deterministically reproduced inputs. The screen uses the frozen prior before each primary batch and the final prior on both follow-ups. The current planner receives a fixed generation 08 support hint, degree cap 16 and budget 32. It prefers a full direct scan when sufficient data and budget permit one. Native overflow can trigger portable recovery. Each reported success must pass its independent model checker and agree with the reference law. Planner claims also pass the research case minimality objective.

| Published panel | Current automatic planner | Screening alone |
| --- | ---: | ---: |
| Primary | 1,000 / 1,000 | 909 / 1,000 |
| Follow-up A | 200 / 200 | 140 / 200 |
| Follow-up B | 200 / 200 | 122 / 200 |
| Total | 1,400 / 1,400 | 1,171 / 1,400 |

On the separate 50-model final panel all three policies solved all 50 with 32 terms. With only $2d-1$ observations for a true minimum order $d$, automatic routing and explicit transfer-first each solved 2 of 50. Direct fitting alone left all 50 open. The short prefix length uses the known order to define a test stratum. The proposer does not receive the reference law. Counts by order are in the JSON file. There were no reported timeouts or false promotions in either run.

For each swap probe, an identity-start factor reduced charged search work for the all-state law from 830 to 552 units. The opposite transfer produced a nonminimal candidate. Fallback found the minimal identity-start law, costing 1,412 versus 950 search units. Overall the checked factor succeeded on 2 of 4 attempts, increased total charged search work from 3,560 to 3,928 units and increased total question and proof bytes from 4,542 to 9,688. The run took about 142 ms without hints and 364 ms with hints, including the independent checks and excluding creation of the prior.

The sample gives no evidence of a net speed gain from trace memory. The planner and screening arms use different review paths. Their wall times include different overheads and a single run on a shared machine cannot establish a speed comparison. All inputs are public development data. No fresh holdout was collected.
