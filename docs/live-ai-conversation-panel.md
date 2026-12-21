# Live AI Conversation Panel

## Purpose

DSFGDL shows the collaboration between the AI Designer and AI Critic as a chronological activity feed. The user can follow how a section is decorated, reviewed, and improved instead of receiving only a finished result.

The panel is a transparent activity log, not a dump of private model reasoning. It displays concise actions, decisions, findings, and generated-result summaries.

## What the user sees

Each section has a conversation timeline with entries such as:

1. **Designer — Creating first draft:** selected visual direction, applied user instructions, and the section being processed.
2. **Designer — Draft ready:** a short description of the proposed decoration, object count, and preview.
3. **Critic — Reviewing preview:** review status and the preview being evaluated.
4. **Critic — Feedback:** specific visible issues, such as inconsistent block detail, weak contrast, empty areas, clutter, or style mismatch. Each finding can identify an affected area when coordinates are available.
5. **Designer — Revising:** a concise summary of which feedback is being addressed.
6. **Designer — Updated draft:** the new preview and a summary of changes.
7. **Cycle result:** approved, needs another revision, stopped, or reached the configured revision limit.

The user can expand an entry to inspect its structured feedback and relevant object/coordinate details. The panel should show timestamps, revision numbers, and clear status labels. It should never pretend that the models are talking in real time if a request is still processing.

## How it will be implemented

### 1. Backend job and event layer

The Python backend will run each section's design/review cycle as a job with a unique job ID. A job owns its section ID, current revision, status, generated plans, Critic results, and ordered event history.

Whenever a meaningful step completes, the backend appends a structured event to that history. Event types include `job_started`, `designer_draft_started`, `designer_draft_completed`, `critic_review_started`, `critic_feedback_completed`, `designer_revision_started`, `designer_revision_completed`, and `job_finished`.

Each event contains a sequence number, timestamp, actor (`system`, `designer`, or `critic`), event type, short user-facing message, revision number, and optional structured data. The event data contains summaries and actionable findings, not hidden chain-of-thought or private internal reasoning.

### 2. Transport to the Geode mod

The first implementation will use a job-start endpoint and a lightweight event-polling endpoint. The Geode mod starts a job, receives its job ID, and periodically requests events after the last sequence number it has displayed. This is simpler to debug and more compatible with the current standard-library HTTP server than introducing a persistent socket protocol immediately.

The API should support retrieving the current job state and requesting only events newer than a supplied sequence number. Polling should stop when the job is finished or the panel is closed, while the backend retains the event history long enough for the user to reopen the panel during that session.

A later optimization may replace polling with Server-Sent Events or WebSockets if live updates need lower latency. The event format should remain transport-independent.

### 3. Geode interface

The Geode mod will open a **Designer ↔ Critic** panel from the DSFGDL interface. It will render the event history as a chronological conversation/timeline, visually distinguishing Designer, Critic, and system entries. Long feedback can be expanded; previews and revision summaries are attached to the relevant entries.

The panel will include the current section, revision count, job status, and final result. Later controls can allow the user to pause, stop, or request another revision. Those controls must call real backend actions; they must not be decorative buttons.

### 4. Connect it to the actual decoration loop

The existing `/api/design`, `/api/critic`, and `/api/revise` service functions will be called by the job coordinator. The coordinator records an event before and after each operation, passes the Designer's plan to the renderer, sends the rendered screenshot to the Critic, and feeds the Critic's actionable revision instructions back to the Designer.

The loop ends when the Critic approves the preview, the configured revision limit is reached, or the user stops the job. The final approved plan is then handed to the native Geometry Dash serializer/importer; it is not treated as an in-game result until that integration exists.

## Example conversation

- **Designer · Draft 1:** Created a detailed tech-inspired layout with 184 planned objects.
- **Critic · Review 1:** The left side is visually sparse, the central structure has weak contrast, and the lower decoration is too repetitive.
- **Designer · Revision 2:** Added detail to the left side, increased separation between the central layers, and varied the lower structure.
- **Critic · Review 2:** The main composition is balanced. One small area still needs stronger contrast.
- **Designer · Revision 3:** Adjusted the highlighted area and generated an updated preview.
- **System · Result:** Approved.

These are illustrative example messages, not results from a real DSFGDL run.

## Implementation status

This document defines the intended feature. The current backend has separate design, critique, and revision endpoints, but does not yet have job IDs, event history, polling endpoints, or the Geode conversation panel. Those are the implementation work required to make the interaction visible in the application.
