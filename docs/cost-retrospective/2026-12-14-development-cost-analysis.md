# Development cost retrospective — 14 December 2026

The available main development sessions represent approximately **386–388 million processed tokens and US$78.5–79.0 at standard GPT-6.1 Sol API rates**. Most of those tokens are repeated, cached context. This is a comparison estimate, **not an invoice, subscription charge, credit deduction or conversion of weekly allowance**.

## Coverage and confidence

- Found 87 project-matching local session records, including this retrospective. The historical snapshot contains 60 top-level sessions and 26 support/review sessions.
- Historical records start on 30 November 2026. The changelog starts earlier, on 28 November; early development and any work on other devices, Claude or ordinary ChatGPT are outside this evidence.
- Excluded this retrospective from the totals. Its own usage continues to accrue.
- Confirmed the two Room B sessions share the same turn ID and identical usage. Counted that work once, removing 1,585,248 tokens and $0.478952 from the standard-rate comparison.
- The main priced table contains 57 GPT-6.1 Sol session records after that exclusion. One additional Luna session has 218,867 tokens and remains unpriced here. One top-level session has no recorded usage.
- Support/review records contain another 9,048,892 recorded tokens. Their model is an internal auto-review model without a verified public rate; they are reported separately. Two support records have no recorded usage. Their presence does not establish whether or how they affect the subscription allowance.
- Initial project conversations also share a partially inherited turn. A further overlap of up to 2,213,626 tokens / $0.577711 is visible in the smaller turn's aggregate. Because aggregate turn IDs cannot isolate shared model calls, the headline gives a range; the table conservatively retains this possible overlap.
- Inspected structured trajectories for 11 historical session records, including both duplicate Room B records and both initial project records. Other sessions use the plugin's per-session overview counters. Eleven additional trajectory requests were rejected by its request queue; they were not treated as inspected evidence.
- These are local-record estimates, not an exhaustive billing reconciliation. Model changes within a session, Fast/Ultrafast, API long-context premiums, cache writes and separately billed tools are not reconstructed by the standard-rate comparison.

## Recorded main-session token breakdown

| Component | Tokens | Standard API comparison |
| --- | ---: | ---: |
| Uncached input | 10,232,767 | $20.47 |
| Cached input | 376,020,352 | $37.60 |
| Output, including reasoning | 2,098,187 | $20.98 |
| Total before the additional initial-turn overlap adjustment | 388,351,306 | $79.05 |

**97.35% of input tokens were cached.** The 388M figure measures cumulative processing across model calls; it is not 388M tokens of newly authored material. Reasoning tokens are already included in output and must not be added again.

Method, using rates checked on 14 December 2026:

```text
USD comparison =
  (input_tokens - cached_input_tokens) / 1,000,000 × 2.00
  + cached_input_tokens / 1,000,000 × 0.10
  + output_tokens / 1,000,000 × 10.00
```

The [official GPT-6.1 Sol model page](https://developers.openai.com/api/docs/models/gpt-6.1-sol) publishes these standard rates, plus qualifications for cache writes, long context and faster service tiers. The inspected complete-price Room B and elevation trajectories agree with this simple comparison. Some other trajectory totals have partial price coverage because support models are unpriced.

## Development phases

Dates use Australia/Brisbane. Entire conversations are assigned to their starting date; they can span later work. These are broad chronological phases, not exact feature attribution.

| Starting dates | Broad phase | Main processed tokens | Standard API comparison |
| --- | --- | ---: | ---: |
| 11-30–12-01 | Foundation and room catalogue | 107.04M | $20.58 |
| 12-02–12-04 | Curation, reconstruction pilot and coverings | 72.42M | $13.55 |
| 12-05–12-07 | Editor refinement and object index | 35.37M | $6.65 |
| 12-08–12-09 | Plan references, source processing and tools | 60.26M | $13.90 |
| 12-10–12-12 | Annotations, reassignment, exports and 3D restart | 51.69M | $11.94 |
| 12-13–12-14 | Room/whole-building previews and packaging | 61.57M | $12.43 |
| Total | Main GPT-6.1 Sol sessions | 388.35M | $79.05 |

The first phase includes infrastructure that enabled later floors. Current release 2.19.0 includes ten-level structural previews, the combined furnished first floor, Rooms A–I, an annotation editor with saved history, source-processing CLIs and packaged offline reviews. See [README](../../README.md) and [CHANGELOG](../../CHANGELOG.md).

## Representative exercises

These figures describe whole conversations, including their follow-ups and checks. A conversation's opening title can understate its final scope.

| Exercise | Recorded main tokens | Standard API comparison | Interpretation |
| --- | ---: | ---: | --- |
| Room extraction / spatial framework conversation | 59.26M | $11.04 | Foundational work over 18 turns; not a cost per floor |
| Room A usefulness / reconstruction follow-up | 26.67M | $4.96 | Six-turn pilot and associated work |
| Floor-covering reference feature | 19.45M | $3.60 | Substantial editor/data integration |
| Independent floor-plan annotations | 17.22M | $3.14 | New subsystem and verification |
| Restarting 3D generation | 12.59M | $3.77 | New modelling work and review |
| Room D / remaining rooms / combined F1 conversation | 18.23M | $3.76 | Multi-room follow-up, not a per-room figure |
| Ten-level building / release / packaging conversation | 14.66M | $2.79 | Mixed modelling and delivery work |
| Room B using the established approach | 1.59M | $0.48 | Best bounded example of reuse; counted once |
| Elevation conversions and source persistence | 0.45M | $0.17 | Owner-supplied measurements reduce interpretation |
| Open Space visibility fix | 0.49M | $0.15 | Small targeted behavioral change |

Evidence examples in the JSON snapshot: Room B turn 1, records 26–28 and 56 show the request to avoid further photo analysis and the completed review. The elevation conversation's turn 3, records 24–36, covers source references. The combined floor-1 conversation ends at turn 4, record 309. The ten-level task also contains release and ZIP packaging work in turns 4–6, so its total cannot be assigned wholly to geometry.

## What drove usage

1. **Foundations and interpretation:** implementing reusable geometry/editor workflows and resolving architectural uncertainty cost more than applying an established method to another room.
2. **Repeated context:** long conversations repeatedly process project instructions, earlier messages and tool results. Caching substantially reduces the API comparison price, but the raw token count remains large.
3. **Mixed tasks:** release, archive preservation, browser checks and packaging are often bundled with feature work. Opening titles such as “commit and push” do not identify everything performed.
4. **Local compute versus agent work:** the existing reconstruction scripts build locally. Running them yourself does not call a model. Asking an agent to inspect, alter or review their results consumes inference.

## Ballpark for upcoming work

These are planning estimates extrapolated from this project, not measured future costs or guaranteed bounds. Token ranges and dollar ranges are independent rough guides because cache rates and context size vary.

| Bounded task | Processed token allowance | Standard API comparison budget |
| --- | ---: | ---: |
| Run an existing generator yourself | 0 inference tokens | $0 inference |
| Small editor or geometry fix | 0.3–2M | $0.10–0.75 |
| Another room using an established pattern | 1–5M | $0.40–1.50 |
| Architecture pass on one annotated floor | 3–15M | $1–4 |
| New stair/void/alignment logic or difficult source interpretation | 10–30M | $3–10+ |

For **F2–F6 architectural passes**, allow roughly **$10–30 equivalent**, including a modest integration/rework allowance. Add **$3–10+** for a separate difficult stair/alignment exercise. Detailed furnishings, photo textures and a constrained walkthrough are outside this estimate. Annotation completeness and unresolved source conflicts could move costs beyond these ranges.

The near-term sequence in [the next-stage plan](../3d-next-stage-plan.md) remains appropriate: resolve supporting-wall/opening behavior on F1; review connections and partitions; apply supported heights and stair voids; then repeat floor by floor. A reusable geometry fix can be more economical than repeatedly compensating in individual room configurations.

## Interpreting the remaining 13%

The latest inspected historical task recorded **87% weekly usage consumed**, matching the reported 13% remaining. Its recorded reset was **Saturday 19 December 2026 at 2:38 pm Brisbane time**. This is a persisted sample, not a live account check.

Do not convert $79 or 388M tokens into weekly percentages. This snapshot lacks the account's allowance denominator and complete shared-account usage. OpenAI describes [shared ChatGPT/Codex allowances](https://help.openai.com/en/articles/20001625-understanding-chatgpt-and-codex-usage-limits); consumption depends on model and task. The [Codex pricing guidance](https://chatgpt.com/codex/pricing/) also distinguishes included usage from credits.

With 13% remaining, a sensible next unit is **one bounded room or geometry correction**, with a usage check afterward. These records do not justify a promise that the remaining allowance covers a whole floor. Use local rebuilds for repeated visual inspection, provide object IDs and specific discrepancies, reuse saved annotations before requesting new photograph interpretation, and keep unrelated feature work in focused conversations with a short handoff.

## Saved evidence and validation

- [Per-session CSV](2026-12-14-task-breakdown.csv): all 86 historical session rows, usage fields, comparison prices and inclusion status.
- [Evidence JSON](2026-12-14-session-evidence.json): session overview snapshot plus selected trajectory statistics, turn IDs, costs, quota samples and bounded message summaries. No raw tool inputs/outputs or hidden instructions were exported.
- Arithmetic checked against the exported CSV and the inspected complete-price sample. No application code changed; application tests were not run.
- Files are local and uncommitted. Nothing was pushed or published.

