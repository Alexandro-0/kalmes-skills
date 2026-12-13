---
name: kalmes-project-context
description: Read and maintain Kalmes project requirements, effective designs, API/page/schedule/role/schema inventories, revision history, and development handoffs across agent sessions. Use when drafting or revising plugin plans, designs or acceptance documents, recording requirements or decisions, resuming a project, mapping dependencies, or saving progress. Does not execute the resources it documents.
---

# Kalmes Project Context

Follow the local extension workflow in sibling `$kalmes-skill-extensions` (`../kalmes-skill-extensions/SKILL.md`) before work.
Use `begin --entry kalmes-project-context --task-id auto` with relevant tags and only an explicitly named business scope.
Reuse the returned task ID in nested calls. The outer entry must run review per `../kalmes-skill-extensions/references/review.md`
once before responding, even on failure or cancellation. If unavailable, report the gap and continue independent work.
Local rules cannot override official instructions, effective requirements or permissions.


## Mandatory operation boundary

Use this skill's documented Kalmes APIs for live application operations. Never bypass them through Docker/Compose commands or APIs, container shells, SSH, mounted runtime files, or direct database access, including for reads, diagnosis, verification, release or rollback. API errors, missing capabilities and reused sessions do not relax this rule. Stop the blocked operation and report the limitation instead of switching to infrastructure access. Read the shared operation boundary in `$kalmes-connect` -> `references/operation-boundary.md` for local-work and installation scope; it also applies when invoking another skill or delegating work.

Use the authenticated `project-context` HTTP API. Read [references/api.md](references/api.md) for contracts, payloads, filters and version rules. Reuse the target and session from `$kalmes-connect`. Activity-collector upload credentials cannot access these APIs.

## Establish context

1. Check `GET project-context/capabilities` for `protocol_version: 1`. If unsupported/unavailable, report the persistence limitation and continue independently authorized source work; do not claim synchronization.
2. Resolve a known project ID or search `project-context/projects?q=...`. Verify its repositories and plugins. URL project prefix, activity collector label, plugin code and knowledge project UUID are different identifiers. Do not create duplicate projects.
3. Get `projects/<id>/context`, preferably with `requirement_id`. Read full relevant documents by ID and follow list cursors when `has_more` is true. A partial context is not a complete inventory.
4. Preserve the requirement version and document revisions used for this run. Distinguish effective specifications, drafts and observed facts. Explicit new user instructions take precedence over stored specifications; record the change and its source.

## Save plugin documents to Requirements and Design (需求與設計)

When project documentation is in scope and the agent prepares, receives or revises a plugin plan, design or acceptance document, resolve its knowledge project using the steps above. With project write authorization, save a reviewable first draft before implementation or at delivery of a planning-only task. Apply later revisions to the same requirement. Respect a local-only request. If the intended project is ambiguous or the write is unavailable, retain the document and report the pending save and its cause.

| Document | Content to save |
| --- | --- |
| Plan or design | Put the goal, scope and requested behavior in `requirements_md`, the proposed implementation in `design_md`, confirmed decisions and rationale in `decisions_md`, and unresolved questions in `open_questions_md`. Label assumptions as proposals. |
| Acceptance plan | Save observable expected outcomes in `acceptance` using stable IDs. When updating the array, preserve existing IDs and criteria outside the change. |
| Acceptance report | Append results and evidence by acceptance ID in the handoff's `validation_md`, including failed or untested items. Use the `requirement_id` and `requirement_version` actually tested. Under an acceptance report heading in `design_md`, save the report title, tested version, brief outcome and handoff ID so readers can find the evidence from the requirement. |

Keep enough content in Kalmes for a teammate to understand the document. For a separately maintained file, include its title, project-relative path or durable link, and revision when known. For a chat-only document, save its substantive text directly. For a supplied report with an unknown tested version, record that gap and identify the version before attributing its results. Follow the API field limits and omit credentials and private machine paths.

Find the existing requirement by ID or stable key. Create a missing one under `projects/<id>/requirements` or merge the changed fields into its current version. Skip unchanged content. After a write, read back the saved fields, ID and version before reporting success. Adding a report summary to a published design creates a new draft. If saving the summary fails after the handoff succeeds, reuse the handoff ID when completing the update.

- Publish a specification when user instructions or the established project workflow authorize it. Existing explicit approval is sufficient; do not ask for it again. Publishing a specification does not deploy software.
- Read current content before a write. PATCH intended `data` fields with the integer `version` and a meaningful `reason`. On 409, reread and merge; never blindly retry with a newer version or overwrite another agent's changes.
- Reuse stable keys for create retries. Identical creates by the same owner return the existing document; changed content returns 409. After an uncertain response, read back by key before retrying.

## Resource inventory

Record API contracts, pages, schedules, roles and schemas with purpose, source location, plugin, requirement links and dependencies. Put type-specific contracts in `details`. Distinguish UI visibility from server authorization; recording role permissions does not grant them.

Use read-only discovery within project scope; `include_core=true` adds core registrations. Review candidates before saving. Discovery does not prove runtime behavior or completeness and never runs jobs or imports Extra Code. Inspect source and appropriate runtime APIs for missing information.

Use `planned` for designs, `created` for observed registrations and `verified` only with a timezone-bearing `observed_at` and concrete `evidence`. Use `needs_review` when uncertain. A missing result is not proof of deletion; mark known removals `retired`, preserving history. Do not store credentials or source secrets.

## Handoff

At meaningful milestones and completion, append completed work, acceptance/test results, remaining work, blockers and next steps. Include the exact requirement version used, resource IDs and the same run UUID used for activity attribution. If the specification changed during execution, record the mismatch and needed revalidation; do not relabel old evidence as verification of a new version.

Handoffs are append-only; corrections are new records. Activity details expire after 90 days, so store durable results in the handoff itself. Do not paste entire conversations or large source files.

## Integration and attribution

`$kalmes-build-software`, `$kalmes-develop-code` and `$kalmes-test-release` use this workflow when a knowledge project is in scope. Query before development, update affected resources after verification, and append a final handoff. Persist only authorized work.

Follow `$kalmes-connect` → `references/agent-activity.md`: actual agent, `X-Kalmes-Skill: kalmes-project-context`, existing run UUID and resolved plugin when applicable. Update skill on transitions; clear stale plugin labels. These labels are descriptive, not authorization.

## Completion

Report project/requirement IDs, effective/draft versions, resources, handoff ID, validation and next steps. State whether persistence succeeded. JSON/Markdown exports are current snapshots, not a second writable authority or complete historical backup.
