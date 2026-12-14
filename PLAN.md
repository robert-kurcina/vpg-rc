# Russian Campaign — Playtesting and maintenance

Revision 557 | Gameplay rules CLOSED | Active UAT remediation | Author-led playtesting

## Accepted scope

Five independent browser games: Battle for Moscow, The Arduous Beginning, Target: Leningrad, Objective: Kiev and Kiev–Odessa. Shared engine, renderer and Standard CRT; scenario-specific source configuration. Historical defaults retained, including original Moscow stacking. Optional Advanced CRT, graduated victory and symmetric Moscow double stacking retained.

- DONE: historical gameplay implementation within agreed scope; human/human, human/AI and AI/AI; source-bound map and counter rendering; save/resume, Undo/Redo, mission-local storage, startup and recovery.
- DONE: immutable topology reuse, canonical campaign snapshot reuse, ZOC indexing and reproducible split browser bundles.
- DONE: integrated browser acceptance, four historical live campaigns, focused rules, source references, static distribution and controlled operational parity. PR44 run 45765064661: nine active jobs passed; optional CPU profiling skipped.
- DONE: general optimization and repository release consolidation. No further gameplay implementation milestone is required.

## Current activity

The author will examine UX through actual play. No speculative UX changes, automated UX redesign or new feature development is authorized. The explicitly approved UAT remediation below is active; the rationalization backlog remains deferred. Do not initiate changes until concrete playtesting feedback or an explicit new request is supplied.

When a defect or improvement is reported, record the affected game, phase, device/input method if relevant, observed behavior and desired behavior. Prioritize gameplay correctness and lost or corrupted progress over inconvenience and cosmetic issues. Reproduce with existing tools, preserve accepted rules and artwork, make the narrowest appropriate shared-engine change, and verify affected behavior. Do not require the author to supply all diagnostic details before investigating. Record decisions in this plan only as needed.

## Active UAT remediation — 2026-12-14 (author-approved)

Concrete author screenshots show a mission-load error ("ResizeObserver loop completed with undelivered notifications"), clipped upper map hexes, and an air counter straddling 0102/0103. Affected routes and browser lifecycle details require reproduction; the screenshots do not establish a root cause or authoritative air occupancy. The author also approved direct counter movement, movement-envelope highlighting, combat-selection hex highlighting and desktop hover indication of action-eligible counters. This bounded scope takes precedence over the previous closeout and rationalization backlog; gameplay rules remain closed.

| Priority | Status | Deliverable and exit criterion |
|---|---|---|
| P0 | CI/UAT PENDING | Reproduce loading failures across all five production routes, fresh and saved missions, resize/rotation and retry. Trace observer callbacks, layout dependencies and error classification. Remove actual resize feedback where present; distinguish recoverable observer notifications from genuine initialization failures without globally swallowing errors. Preserve saves and retry/teardown integrity. |
| P0 | CI/UAT PENDING | Correct viewport sizing and toolbar clipping; verify complete map bounds, fit, scroll/pan and zoom on desktop and narrow portrait/landscape layouts. |
| P1 | CI/UAT PENDING | Verify air-unit occupancy against source rules and authoritative state. Center a lone air counter in its occupied hex; offset accompanying air counters within the same hex without obscuring ground selection. Do not change rules or imply hexside occupancy unless source-supported. |
| P1 | CI/UAT PENDING | Shared movement interaction: click counter to select, click legal destination to commit; alternatively click-drag counter and release over legal destination to commit. Both use existing authoritative legal destinations and command validation, including phase, ownership, stacking and action constraints. No parallel movement engine. |
| P1 | CI/UAT PENDING | Highlight the selected origin hex and legal destination hexes with translucent fill and thick same-color perimeter around each edge-connected group. Draw only exposed edges, including boundaries around excluded holes; retain ordinary internal hex lines, terrain, numbers and counter legibility. Derive edges from canonical hex topology, not screen proximity. Compute on selection/state changes, not every pointer move. |
| P1 | CI/UAT PENDING | Release a dragged counter in its origin hex to swap it with the immediately underlying counter when present; same-hex click-swap remains available without making initial selection ambiguous. Stack order is presentation-only unless existing rules explicitly give it gameplay meaning; never consume movement or alter authoritative state for a visual reorder. Keep air and ground independently selectable. |
| P1 | PARTIAL — CI/UAT PENDING | Pointer Events for mouse/touch/pen, movement threshold, pointer capture and cancellation. Drag counter preview without changing state; invalid/outside release restores origin, Escape/pointer cancellation aborts, and no duplicate click dispatch after drag. Empty-map drag pans; pinch zoom cancels pending counter drag without committing. Preserve tap-to-select/tap-to-commit. |
| P1 | OPEN | Browser regression and UAT: all five routes, viewport/observer lifecycle, genuine error handling, legal/illegal/stacked destinations, contiguous/disconnected/hole outlines, same-hex reorder, cancellation, stale selection after phase/AI/Undo/Redo/load, touch pan/pinch and exact command equivalence between click and drag. Regenerate affected runtime bundles and run applicable existing acceptance. |

Implementation sequence: first a focused P0 loading/layout PR; then P1 air placement and shared counter interaction/overlay PR(s). Keep highlight palette, line thickness and drag threshold configurable or aligned with existing renderer conventions; exact values are implementation choices. Revalidate legality at commit time; cancel or refresh pending interaction when authoritative state changes. A single initial selection click must not accidentally reorder a stack; explicitly distinguish subsequent same-origin swap from initial selection. No new game rules, save schema, AI changes, artwork or speculative optimization.

Close only after relevant CI passes and observed defects are resolved; physical-device UAT remains author-led. Previously deferred work remains deferred. Origin clarification: include the selected unit's actual hex in the visual union even when no legal destinations exist; never add it to the authoritative destination list or destination hit targets. PR76 CI run 49352424941 passed eight jobs but failed the Moscow drag-state comparison (line 332); source review found explicit pointer-events=all in the cloned counter art can override the preview root's inherited pointer-events=none, intercepting drop hit testing. The candidate disables pointer events throughout the clone and adds a real destination hit assertion; confirmation pending. Do not close drag validation until equivalent state is demonstrated. P0 candidate: the shared loading boundary now distinguishes native ResizeObserver diagnostics from genuine exceptions; map resize writes are deferred and coalesced outside observer delivery, with a stable scrollbar gutter. The screenshot toolbar identifies the mechanics lab, whose odd-column hex geometry extended above the SVG viewBox; the lab-only coordinate translation and matching canvas padding correct that calculated clipping. Browser regression covers delayed startup, genuine failures, retry, all five production routes and both illustrated lab configurations. CI and physical UAT are pending; the original browser failure has not been reproduced interactively. P1 air placement candidate: mechanics-lab support markers use their actual scenario hex, centered when alone and a smaller separate row below ground stacks when co-located. Inspect independently by mouse or keyboard, without assigning support or selecting ground orders. Historical Air Corps and Fleet retain their source-bound Support Window, rather than being given invented map positions. Browser regression covers Frontier Stacks and Kiev Exceptions lab configurations. P1 click foundation candidate: shared presentation-only movement intent and adjacent swap ordering; native Moscow, four historical controllers and lab use existing authoritative movement actions. A direct click on an occupied counter selects that counter (preserving Moscow's tested selection contract); click the exposed legal hex to commit, and later drag onto the occupied hex to commit. A second click on the selected origin counter swaps with the immediately underlying counter or clears selection if none. Invalid empty-hex clicks and Escape clear pending selection. Historical multi-route destinations still require the existing Orders choice. PR73 CI run 49349271305 passed eight jobs, including four live campaigns and production hosted acceptance before the lab step; the lab assertion failed during a scenario switch with the same air1 identifier. The candidate waits for scenario activation before checking that identifier; confirmation pending. Focused pure intent/stack tests and native/lab browser swap checks added. P1 drag candidate: one shared pointer gesture controller mounted on stable map hosts, nine CSS pixel threshold, pointer-inert counter preview, state-identity checks, fresh legal destination validation, occupied-hex and origin releases, cancellation on Escape, pointer loss or second touch. Native and historical adapters reuse their existing click commit handlers; lab adapter reuses clickHex. Existing production touch navigation arbitrates counter drag versus empty-map pan and pinch. Real mouse occupied-destination and Escape regression added for Moscow; all-route drag and physical touch/pen validation remain open. P1 movement-envelope candidate: shared topology-based exposed edges, translucent blue legal fills, 3.5 CSS pixel non-scaling perimeter, no thick shared interior borders, independent disconnected outlines and hole boundaries; applied to native, historical and lab movement only. Existing setup, combat, retreat and support overlays remain distinct. Focused topology tests and native rendered-overlay checks added. PR75 CI run 49351550079 passed eight jobs but failed mission-browser at the pre-existing Moscow repeated-selection assertion: the approved second click now clears selection or swaps, rather than leaving the counter selected. Updated the test to cancel explicitly before fresh selection; rerun required. Drag tests were not reached in that failed run. PR74 was merged with CI still running when inspected; no local browser execution claimed.

## Battlefield interaction quality — author-approved additions (2026-12-14)

### Reference baseline

These are design references, not requirements to reproduce another game's rules or UI, nor certification of AAA quality. Preserve original Russian Campaign counters, map geometry, CRT, source visibility and command semantics.

- Primary: John Tiller / Wargame Design Studio Panzer Campaigns: reachable-hex overlays, organization highlighting, roaming inspection, keyboard/toolbar navigation. Official WDS [4.05 deep dive](https://wargameds.com/blogs/news/panzer-modern-amp-first-world-war-campaigns-version-4-05-deep-dive), [News From The Front](https://wargameds.com/blogs/news/news-from-the-front), and [4.05.1 updates](https://wargameds.com/blogs/news/the-final-panzer-campaigns-4-05-1-updates).
- Secondary: Unity of Command II: contextual movement arrow and prospective status, reversible-action feedback. [Official manual](https://cdn.fastly.steamstatic.com/steam/apps/809230/manuals/Manual_-_Unity_of_Command_II_-_Revision_8.pdf). Do not import its single-attacker combat rule or fog-of-war restrictions.
- Secondary: Gary Grigsby's War in the East 2: layered map/unit context, multi-unit combat selection and contextual overlays. [Interface](https://dornshuld.com/rules/wite2/6-0.html), [ground movement](https://dornshuld.com/rules/wite2/22-0.html). Avoid reproducing its information density and modifier-heavy input requirements.
- Web accessibility baseline: [WCAG 2.2](https://www.w3.org/TR/WCAG22/), especially visible focus, use of color, non-text contrast, dragging alternative (2.5.7), pointer cancellation and minimum target size where applicable. [Microsoft game accessibility guidance](https://learn.microsoft.com/en-us/windows/uwp/gaming/accessibility-for-games). Use as engineering guidance; no blanket conformance claim.

### Active priorities

| Priority | Status | Deliverable and acceptance |
|---|---|---|
| P0 | CI PASSED — PHYSICAL UAT PENDING | Finish prior stabilization before expanding UI: PR77 run 49363046515 passed eight jobs and five-route hosted acceptance including Moscow drag parity, origin envelope, touch navigation, saves and exact restoration. Lab air geometry passed both cases. Remaining lab failure selected Amber during Violet replacement; fix fixture to advance Violet to normal movement and select its actual stack at 0502. Check phase, origin fill, exact unchanged log and adjacent swap. PR78 run 49366996914 completed successfully. |
| P1 | PARTIAL — CI PENDING | Combat selection: highlight occupied hexes of selected attacking units, including multiple units and stacks (deduplicate by hex). Distinguish selected defender and engine-legal targets from attacker hexes, committed battles and unavailable units using persistent visual semantics. In defender-first flows, show legal candidate attackers separately from selected participants; preserve existing selection order and declaration/commit semantics. Do not fill gaps or imply intervening hexes are eligible. Shared outline helper for selected-attacker group where useful; target hexes retain separate boundaries. Deselect, Escape, phase/actor transition, declaration, Undo/Redo and restore refresh overlays from authoritative state. No combat on hover. |
| P1 | PARTIAL — CI PENDING | Desktop hover: highlight the individual counter under a fine hover-capable pointer only when it has at least one current engine-validated action appropriate to the phase and interaction context. Use a distinct thin outline/contrast treatment and cursor; selected counter styling takes precedence. Inspect ineligible/enemy counters without falsely suggesting an order; valid enemy targets get target styling, not friendly availability. Suppress transient hover while dragging, AI controls play, or modal/mandatory resolution blocks orders. Keyboard focus is visible and equivalent action availability is conveyed without hover; touch uses existing tap context. No movement enumeration per pointer event: derive eligibility from existing action catalogue or lazily cache per authoritative state/context. |
| P1 | OPEN | Shared visual-state contract and regression: distinguish hover, focus, selected, eligible target, committed/used, unavailable and concealed; use shape/line treatment and text in addition to color, preserve printed values, no secret face leaks. Reuse existing activation badges and contextual strip. Verify exact unchanged state for hover/selection/cancel, multiple attackers sharing hex, disjoint attackers, defender-first, illegal target, support and combat locks across all five games and lab where applicable. |
| P1 | OPEN | Finish all-route movement drag equivalence and touch/pen cancellation tests; physical iOS/Android and desktop UAT. Test legal/illegal/outside/origin drops, pinch and stale state, with actual command receipts. |

Combat overlay candidate: shared deduplicated occupied-hex polygons; native selection and defender-first adjacency, authoritative attacker-first targets and declarations; historical checked battle proposals and committed target hit areas; lab selected attackers and declarations. Clear/Escape refresh overlays. Historical committed attacker coverage and lab eligible-target coverage remain to be qualified/extended, as do exact browser selection-state tests. Focused role precedence and deduplication tests added. No local browser execution. PR79 run 49370881482 passed all active CI. Desktop hover candidate: shared delegated fine-pointer/focus treatment, lazy rendered-node eligibility cache, selected outline takes precedence; native session legal actions, historical action catalogue/proposals, lab legal moves and detached simultaneous declaration checks. Clear during pointer press/drag, no touch hover or state mutation. Native real-browser hover assertion added. Historical committed attacker and lab eligible-target combat overlays, full hover context coverage (including setup/support and group-only combat), device/browser validation remain open. Also correct lab empty-hex drag numeric ID recognition. No local browser execution.

PR80 CI run 49374856612 completed successfully. Follow-up candidate: historical combat overlays now derive unresolved committed participants from the authoritative combat declaration and resolved battle ledger, including selected battle during its resolution; mechanics lab simultaneous combat target overlays validate declarations against detached state, with no live mutation or dice. Hosted regression checks historical proposal selection and clear against unchanged save where the Arduous opening exposes proposals. Non-simultaneous lab combat target eligibility, group-only hover, setup/support coverage and all-route drag equivalence still open. Physical UAT pending; no local browser execution.

PR81 CI run 49378667200: eight jobs passed; hosted browser failed at Arduous battle proposal visibility. The regression used the contextual phase-action button, which can advance combat instead of opening the battle panel. Corrected to invoke the existing shell navigation directly and assert exact save preservation before selecting a proposal. Rerun required; no production rules or interaction changes in this correction. Hold further feature work until CI is green.

### Research-derived candidates — DEFERRED pending explicit author approval

P2: contextual hover inspection (hex/terrain and visible counter state, no extra panel needed); next/previous actionable unit navigation; optional movement route preview when the existing action catalogue resolves one unambiguous path; combat summary using already-exposed CRT/odds and participating units; compact keyboard shortcut help and overlay legend. First audit existing affordances; implement only concrete gaps with measurable benefit. No invented odds, route choices or hidden strengths; no automatic attack or forced selection changes.

P3: additional layer toggles, organization/HQ overlays only if source data and gameplay warrant them, configurable palettes and shortcut remapping, polish/animation/audio. Defer 3D, new graphics engines, wholesale toolbar redesign and added gameplay systems. No implication these are needed for current closeout.

Quality gate: player can identify what may act, what is selected, where an action applies and whether it has committed without reading the manual or relying on color alone. Record representative desktop and mobile screenshots and compare the same interaction across engines. Preserve existing original artwork and rules, avoid new dependencies, and measure any noticeable interaction latency before optimizing. AAA is an aspirational quality target, not a claim or a new budget/scope commitment.

## Previous mobile UX closeout — author-approved

PRs 65–69 introduced responsive layout, touch navigation, selected-counter context, gesture safety and five-campaign viewport regression coverage. The scope is now limited to the following high-benefit work. No further mobile feature expansion without concrete UAT findings.

| Priority | Status | Exit criterion |
|---|---|---|
| P1 | IMPLEMENTED | Show source-visible selected-counter combat/movement ratings, condition and location; do not disclose concealed faces or invent numerical ratings. |
| P1 | IMPLEMENTED | Present selected air/fleet support, combat and retreat context and link to the existing authoritative decision controls. No parallel action dispatch. |
| P1 | CI/UAT PENDING | Exercise real counter selection, touch navigation and accidental-order prevention on phone portrait/landscape; Chromium touch regression added, physical iOS/Android device UAT outstanding. |

PR69 corrected acceptance [46344050168](https://github.com/robert-kurcina/vpg-rc/actions/runs/46344050168) passed. The closeout batch adds Chromium CDP touch drag, pinch and cancellation checks across all five games, exact state preservation, and native selection cancellation. New regression results remain pending until CI completes.

### Physical-device UAT

On iOS Safari and Android Chrome (where available), open a fresh mission and play at least one turn of Moscow and a representative historical campaign. Repeat in portrait and landscape.

1. Select a counter; confirm printed ratings, condition, location and contextual orders. For concealed counters, verify only visible information is shown.
2. Drag the map with one finger, pan with two, pinch in/out, cancel a gesture and immediately tap a counter. Verify no unexpected movement, placement, combat or support action. Check all map edges at high zoom.
3. Exercise Width and Screen fit, rotate the phone, and reopen the information panel and settings. Confirm controls remain reachable and the map usable.
4. Complete a legal movement and combat decision; exercise support/retreat where available. Verify the contextual strip follows the active decision, including after Undo/Redo, save/resume and human/AI handoff.
5. Record scenario, phase, device/browser, orientation, reproduction steps and expected/actual result for each defect. Prioritize unintended orders, lost progress and inaccessible mandatory controls.

After CI passes, this previous closeout is complete; physical-device UAT remains author-led. The active UAT remediation above supersedes closure for its explicit scope. Automated Chromium touch emulation does not establish physical-device usability.

## Standing dispositions

- REJECTED: Oberlabs UX parity as a development goal; retain historical rules and CRT provenance.
- REJECTED: WASM and associated conversion/prototype infrastructure.
- DEFERRED: cosmetic, mobile/tablet and rulebook editorial changes until requested or identified in playtesting.
- DEFERRED: Web Workers or WebGL unless a concrete latency/rendering problem warrants them; no automatic architecture work.
- DEFERRED: optional AI enhancements and further rule variants unless explicitly requested. Unified grand campaign is absolute last priority.
- EXTERNAL: third-party redistribution rights unresolved. Do not infer public redistribution authorization.
- LIMITATIONS: representative exact operational equivalence does not establish exhaustive coverage; AI grade strength ordering remains provisional. Source-bound Leningrad and Odessa provenance retained.

## Maintenance and evidence

Keep the browser-only runtime, one shared implementation and configuration-driven differences. Preserve source assets, historical evidence, linked map exports, fixtures and reusable tests. Generated browser bundles are runtime assets; regenerate and verify after relevant source changes. No bulk deletion without dependency evidence. Keep the staged static distribution separate from the development repository.

Final controlled Kiev (seed 7, grade 3/3): 433 exact receipts, authenticated campaign equivalence, Soviet victory; Chromium 10.589s, Node 8.076s (PR44). Original Chromium 28.941s; observed 2.733x across separate runs. Same-run topology Node gain 1.878x; subsequent snapshot/ZOC Node gain 1.114x (10.21% time reduction). Do not multiply separate-run gains as a single measured result.

Evidence: [final acceptance](https://github.com/robert-kurcina/vpg-rc/actions/runs/45765064661), [topology qualification](https://github.com/robert-kurcina/vpg-rc/actions/runs/45763742040), [snapshot/ZOC qualification](https://github.com/robert-kurcina/vpg-rc/actions/runs/45764794647). Full completed plan: plans/archive/PLAN-revision-531.md. Earlier plans 524 and 490 retained.

## Deferred backlog — bounded rationalization closeout

Author-approved scope reduction: prioritize return on effort; gameplay remains closed. Retained for tracking; do not resume R1–R4 during active UAT remediation or without explicit authorization. The former P0–P8 and A–F backlog and detailed implementation history are retained in [the rationalization history](docs/codebase-rationalization-history.md), not active commitments.

Completed: inventory baseline (P0), storage lifecycle defects (P1), selected helper and controller consolidation, browser snapshot and map indexing (A), receipt hash and journal access (B), lazy AI history and command lookup (C), and active test manifest/runner (D1). PR61 corrected run [46060037699](https://github.com/robert-kurcina/vpg-rc/actions/runs/46060037699) passed all ten executed jobs including operational parity. PR62 run [46060428401](https://github.com/robert-kurcina/vpg-rc/actions/runs/46060428401) passed all nine executed jobs; optional profiling and parity skipped. The current focused suite is documented in [development layout](docs/development-layout.md).

| Priority | Status | Deliverable and exit criterion |
|---|---|---|
| R1 | NEXT | Profile before optimizing. Use existing CPU profile and operational parity jobs; compare pinned pre-follow-up revision 49afc8c9ee5bd1b7f13e5b700908e4393e517045 and current revision on the same environment, identical Kiev seed 7 / grade 3/3 / standard CRT / historical victory. Prefer multiple unprofiled runs per revision and report median and range, exact campaign equality, sampled CPU hotspots and available memory evidence. Distinguish wall time, CPU samples, heap and disk metrics; report unavailable measurements explicitly. No fabricated cache metrics or extrapolated speed claims. |
| R2 | CONDITIONAL | At most one focused optimization batch for a demonstrated material hotspot or correctness defect, then remeasure and qualify. Prefer a plausible improvement of at least 5% total workload or an independently justified reliability fix; this is a triage heuristic, not a mandatory speed target. If no candidate clears the bar, skip. |
| R3 | CONDITIONAL | Inspect the staged release core JS/CSS boundary, count and size only demonstrably unused browser files. Narrow packaging only if straightforward, evidence-backed, and meaningfully reduces deployment size or risk; preserve dynamic loading, module paths and all five routes. If dependencies are ambiguous or savings trivial, leave the existing verified distribution unchanged. |
| R4 | OPEN | Reconcile active README/PLAN/release metadata and final inventory; run existing full acceptance and representative operational parity on the final revision. Record measured results, supported saves/variants, remaining limitations and closure. No further general refactoring after this unless requested or a concrete defect is reported. |

Dropped: generic helper extraction, arbitrary function-length reduction, mass test/script/fixture consolidation, repository-wide folder moves, deletion of legacy comparison engines, historical audit relocation, and cosmetic naming changes. Keep historical evidence and source provenance at existing paths. Undo checkpoint caching, broad selective DOM rendering, Workers and other architecture changes remain deferred absent measured need. No new rules, AI doctrine, features or artwork.

A1 paired browser benchmark: 12.0867 → 11.8037 s (2.34% shorter); unchanged Node engine 9.570 → 9.391 s, so effect may reflect variance. C1 regression avoided journal reads for 20 of 32 tested decisions (62.5% of that sequence), not a total CPU reduction. No new CPU or heap claim pending R1.

Generated runtime changes must be generated and checked before presenting a review-ready PR. Preserve strict bundle verification; do not weaken CI to avoid stale artifacts.

R1 instrumentation: compare full pinned baseline and candidate worktrees on one runner, three alternating trials per revision with the same measurement-only test harness; require exact cross-revision campaign digest and existing Node/Chromium parity. Record Node process CPU time and heap endpoints (not peak heap or allocation counts); retain existing separate V8 sampled profile. Browser wall time only; hardware cache and disk metrics unavailable. PR branch triggers paired comparison and sampled profile, without changing production code. Results pending.

### Function contracts

- Repeated initialization, synchronization, assignment and cleanup must have defined behavior; duplicate mounting/listeners and poisoned retry state are defects. Stateful game commands are not universally idempotent: a second action may be illegal. Do not silently deduplicate legitimate actions.
- Prefer deterministic pure functions for computations; isolate DOM, storage, RNG and state-transition side effects. Preserve detached snapshots and immutable successor sessions.
- Reuse only identical semantics; keep scenario distinctions in configuration and historical rules authoritative. Preserve serialization bytes, save/checksum formats, error contracts, iteration order and RNG/tie-breaking.
- Establish existing callers and regression coverage before deletion/extraction. Avoid new dependencies, wrappers and complexity unless justified.

### Acceptance and tracking

For each PR record affected paths, evidence of debt, before/after measurements where meaningful, compatibility constraints, tests actually run and remaining limitations. Run relevant existing regressions per change; regenerate bundles from source when required. Gate rules/session/AI changes on exact controlled receipts and saved-state replay, UI/storage changes on real browser lifecycle and persistence where feasible, and packaging changes on static distribution verification. Compare performance on the same configuration; investigate material regressions rather than set an arbitrary speed target. No new rules, art, default policy, save-format changes or UX behavior outside the explicit active UAT scope.

Initial targeted scan confirmed repeated mounting has no guard/teardown, subscriptions lack disposal, and a rejected IndexedDB open can remain cached. Impact in normal single-mount navigation has not been established. Duplicate helper implementations and AI complexity are candidates, not proof of dead code. Repository-wide search returned no results; full inventory is P0, and no debt percentage is claimed.


## Deferred mobile UX — bottom of backlog

- DEFERRED: automatic camera positioning; only reconsider if UAT demonstrates difficulty finding selected counters or legal destinations.
- DEFERRED: persistent per-mission camera position and zoom.
- DEFERRED: minimap.
- DEFERRED: installable PWA and fullscreen presentation.

No active delivery commitment for these items; resume only by explicit author request or evidence of a material UX problem.
