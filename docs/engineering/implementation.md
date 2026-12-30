# OriginSpark engineering mode

Use this workflow to develop Hazertec/originspark. Its 1,008 phases are 84 work items × 12 engineering steps. B1–B4 cover the bridge, review gate, result integrity and distribution tests. IDs 001–080 preserve the enhancement register. A phase is a unit of work. Estimated weeks below were supplied for planning and have not been benchmarked.

| Release | Phases | Scope | Estimated weeks |
|---|---:|---|---:|
| 1.0.1 | 1–60 | Real npm dispatch, review gates, failure reporting and installation | 1–2 |
| 1.1 | 61–252 | Shared runtime, scheduling, evidence, resource budgets and recovery | 3–5 |
| 1.2 | 253–492 | Source identity, typography, vectors, motion and visual QA | 4–6 |
| 1.3 | 493–600 | Approved memory, change history, dependency graph and regeneration | 3–4 |
| 1.4 | 601–720 | Browser journeys, responsive checks, accessibility and corrective patches | 4–6 |
| 1.5 | 721–960 | References, concepts, competitors, search and claim verification | 3–5 |
| 1.6 | 961–984 | Dashboard, review, approvals and measured telemetry | 4–6 |
| 2.0 | 985–1008 | Providers, extension contracts and hosted workspaces | 6–10 |

## Coordinator prompt

> Work in a dedicated branch of Hazertec/originspark. Read AGENTS.md and inspect the live checkout before changing it. Confirm the branch and base revision. Use the existing plan ID when resuming. Otherwise call originspark_plan_project with brief "Implement OriginSpark through 2.0" and policy.mode "engineering". Save the returned plan ID. Never create a plan for each worker.
>
> Read originspark_status. Pick from ready_next only. Retrieve each packet with originspark_get_assignment. For OS-0001 start at packages/npm/src/index.js, follow the stdio bridge to the Python handler, and inspect the actual generated file. Record whether the handler ran, the workspace used and the returned error or artifact. An availability check alone cannot meet B1.
>
> Request one distinct native subagent per eligible phase across the complete plan when supported. Keep the worker pool within actual host limits. Give each writer exclusive ownership of affected files. Workers return results to one coordinator who serializes all plan mutations. If a worker is unavailable, run sequentially and omit agent_run_id. Never invent a session. Reuse the accepted diff and fixture between phases. Keep the implementation author separate from the independent reviewer.
>
> For each successful phase save an immutable workspace evidence file under evidence/<plan-id>/<assignment-id>/ with the revision, command, observed result, changed paths and limits. Record real IDs, explicit status, evidence_refs and a unique idempotency key per attempt with originspark_record_result. Retry transient failures within a budget. Reproduce and repair deterministic failures. Recheck originspark_status after each receipt. A dependent phase can start only after prerequisite success. Keep blocked work visible.
>
> Before crossing each release boundary, inspect the preceding release's evidence, reproduce all mandatory cases and check that approved outputs remain unchanged. Invoke originspark_review to detect missing or changed evidence. An incomplete overall plan is expected before the last release. Do not cross a failed release gate. Report changed evidence and retain the original audit trail. Never merge, publish or deploy on this instruction alone.
>
> At handoff report the plan ID, branch, commit, phase counts, unique host sessions actually reported, unresolved blockers, verified artifacts, and the next eligible assignments. Never equate a generated packet with implemented functionality.

## Calls

Install the Python package from the same revision as the npm client. Set ORIGINSPARK_PYTHON to the interpreter path when needed. Use the same ORIGINSPARK_WORKSPACE across restarts. A prompt lookup is read-only and does not require the Python bridge in npm.

```json
{"jsonrpc":"2.0","id":1,"method":"prompts/get","params":{"name":"originspark_engineering_phase","arguments":{"phase":"253"}}}
```

Create the persistent plan once.

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"originspark_plan_project","arguments":{"brief":"Implement OriginSpark through 2.0","policy":{"mode":"engineering"}}}}
```

The initial eligible assignments are OS-0001, OS-0013, OS-0025, OS-0037 and OS-0049. The final step of every item in 1.0.1 is a prerequisite for 1.1. Slots within a work item run in order. Different items in the same release can progress independently when their code and contract dependencies permit.

## Limits and checks

The MCP server persists a graph and validates receipt files. The connected host schedules workers. The coordinator must serialize writes to a given JSON plan. There is no multi-process write lock or automatic semantic approval. Evidence hashes detect changes at review. They cannot prove the commands in a report ran. Use a new plan if a completed receipt has to be replaced, preserving the earlier plan for audit. Keep evidence free of credentials and private customer data.

Run the Python tests for engineering phases, graph progression and review evidence. Build the npm package and run its tests with ORIGINSPARK_TEST_PYTHON=1 to exercise the real Python manifest path. Test the wheel, npm tarball and Docker image in clean environments before release. The numbered roadmap is a backlog, not a release certificate.
