# scoped_compaction_selection

**Author: Sandeep Belgavi**

Companion to the guide *Delegated Agent Tasks Now Compact Their Own History: Isolation Scopes in ADK Java 2.0* on aicassindra.com
(https://aicassindra.com/blogs/agents/agent_delegated_task_history_scope.html).

`scoped_compaction.py` models which events a compactor would summarize under the rules that google/adk-java commit `012c1f8` added in ADK Java 2.0.0:

- token-threshold compaction (`TailRetentionEventCompactor`) works on the events of one isolation scope, or on unscoped events when the scope is null;
- inside a scope it reads only prompt token counts that the scope's own agent reported (`agentName.equals(event.author())`);
- sliding-window compaction considers only events without a scope.

The synthetic session has 18 events. A help-desk agent delegates a refund check to a task agent in scope `call-7`. The task agent's reported prompts grow from 2,500 to 10,000 tokens over six calls, and a small `lookup` sub-agent in the same scope reports 1,200 tokens last.

Files: scoped_compaction.py, test_scoped_compaction.py, expected_output.json, requirements.txt, .env.example.

## Prerequisites

Python 3.10 or newer; recorded with Python 3.13.5 on Windows 11. Standard library only. ADK is not needed or called.

## Run

```
python scoped_compaction.py
python scoped_compaction.py --threshold 5000 --retain 4
python -m unittest -v
```

## Expected results

Threshold 8,000 tokens, retain 2 events:

| Rule set | Count used | Events compacted |
| --- | --- | --- |
| One history for everything (before 012c1f8) | 3,100 | 0 |
| Unscoped events, new rules | 3,100 | 0 |
| Scope `call-7`, counting only `refund_check` | 10,000 | 11 of 13 |
| Scope `call-7`, counting any author | 1,200 | 0 |

Sliding-window compaction: 18 events eligible under the old rules, 5 under the new.

## Tests

Six tests: the recorded report, the old rules never triggering for the task, per-scope compaction on the task agent's count, the sub-agent count hiding the task without the author filter, sliding-window exclusion of scoped events, and the retained tail.

## Limitations

- A model of the selection rules only. It ignores earlier summaries, token estimation when no count was reported, and the content of summaries.
- Real sessions are built by ADK; event authors here are fixed strings.
- Check your own agents with a real run, as the guide's verification section describes.
