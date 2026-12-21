# Live AI Conversation Panel

## Purpose

DSFGDL shows the collaboration between the AI Designer and AI Critic as a chronological conversation. Users can watch the section being decorated, reviewed, and improved instead of receiving only a finished result.

The two agents should sound like collaborators with distinct, expressive personalities—not like sterile API logs. They can use natural reactions, short conversational phrases, and occasional humor while staying focused on making the level better.

This is a user-facing conversation, not a dump of private model reasoning. Messages show actions, observations, decisions, and concise explanations, never hidden chain-of-thought.

## Character voices

### AI Designer

- Creative, curious, enthusiastic, and receptive to feedback.
- Shares drafts with the user and Critic in a natural way: "Ah... look! Is this good?"
- Reacts to criticism without becoming defensive: "Oh... okay, I see what you mean. I'll fix that."
- Can explain what it changed and ask for another review.
- Should not claim a change is complete until the updated plan and preview actually exist.

### AI Critic

- Observant, direct, strict about visual quality, and expressive.
- Calls out concrete problems in plain language: "Oh... you've got a pile of mistakes here! That hidden spike is visible when it should be hidden. Fix it right now!"
- Can show surprise, disappointment, approval, or excitement, but criticism must target the decoration—not insult or demean the user or Designer.
- Must distinguish confirmed visual errors from uncertain observations. It should point to the affected area or object when possible.
- Should recognize improvements and say when a section is genuinely good.

### System voice

- Neutral and concise for technical status, errors, timeouts, and completion notices.
- Does not imitate either agent's personality.

## Conversation behavior

- The Designer speaks when presenting a draft, explaining a revision, or asking for a review.
- The Critic speaks after examining the actual rendered preview and relevant level data.
- The Critic's conversational message is paired with structured findings: severity, issue type, location/object reference when known, and a precise correction request.
- The Designer acknowledges the feedback and describes its intended fix, then generates the revised plan.
- The Critic reviews the new rendered preview, not merely the Designer's claim that it fixed something.
- Both agents can use expressive punctuation and occasional pauses ("Ah...", "Oh!", "Hmm...") naturally, but messages should remain readable and not become repetitive roleplay.
- The user can watch the exchange live, inspect previews, and expand messages to see the technical findings behind them.
- Never fabricate dialogue or pretend an agent has completed a step that has not happened.

## Example conversation

**Designer · Draft 1:** "Ah... look! I finished the first version of this section. What do you think?"

**Critic · Review 1:** "Oh... you've got a pile of mistakes here! That spike is supposed to stay hidden, but it's visible in the preview. The left side is also too empty. Fix those before we continue!"

**Designer · Revision 2:** "Oh... okay, I understand! I'll correct the spike visibility and add some detail to the left side. Give me a moment."

**Critic · Review 2:** "Much better! The spike is hidden now. The left side still needs a little more balance, though."

**Designer · Revision 3:** "Got it! I've adjusted that area. Take another look!"

**Critic · Review 3:** "Ah, that's more like it. The composition is balanced now. Approved!"

These are illustrative lines demonstrating the intended personalities, not output from a real DSFGDL run. The specific hidden-spike finding must only appear if the level data or rendered preview actually confirms it.

## How it will be implemented

### 1. Backend job and event layer

The Python backend will run each section's design/review cycle as a job with a unique job ID. A job owns its section ID, current revision, status, generated plans, Critic results, and ordered event history.

Whenever a meaningful step completes, the backend appends a structured event. Event types include `job_started`, `designer_draft_started`, `designer_draft_completed`, `critic_review_started`, `critic_feedback_completed`, `designer_revision_started`, `designer_revision_completed`, and `job_finished`.

Each event contains a sequence number, timestamp, actor (`system`, `designer`, or `critic`), event type, revision number, a short expressive user-facing message, and optional structured data. The event also stores a factual summary and actionable findings separately from the conversational wording. This lets the UI show personality while keeping the actual corrections precise and machine-readable.

The Designer and Critic prompts will include separate voice guidelines. The backend will validate the structured output independently of the natural-language message. The Critic must return factual findings and revision instructions; the conversational line cannot replace those fields.

### 2. Transport to the Geode mod

The first implementation will use a job-start endpoint and a lightweight event-polling endpoint. The Geode mod starts a job, receives its job ID, and periodically requests events after the last sequence number it has displayed.

The API supports retrieving current job state and requesting only newer events. Polling stops when the job is finished or the panel is closed, while the backend retains the event history long enough for the user to reopen the panel during that session.

A later optimization may replace polling with Server-Sent Events or WebSockets. The event format remains transport-independent.

### 3. Geode interface

The Geode mod opens a **Designer ↔ Critic** conversation panel from the DSFGDL interface. It renders chronological message bubbles, visually distinguishing Designer, Critic, and system entries. Each agent has a name and visual identity; previews and revision summaries appear alongside the relevant messages.

Users can expand a Critic message to inspect the structured findings, severity, and affected coordinates or object references. The panel also shows the current section, revision count, job status, and final result.

### 4. Connect it to the actual decoration loop

The job coordinator calls the existing `/api/design`, `/api/critic`, and `/api/revise` service functions. It records events before and after each operation, passes the Designer's plan to the renderer, sends the rendered screenshot to the Critic, and feeds the Critic's actionable revision instructions back to the Designer.

The loop ends when the Critic approves the preview, the configured revision limit is reached, or the user stops the job. The final approved plan is then handed to the native Geometry Dash serializer/importer; it is not treated as an in-game result until that integration exists.

## Implementation status

This document defines the intended feature. The current backend has separate design, critique, and revision endpoints, but does not yet have job IDs, event history, polling endpoints, expressive conversation messages, or the Geode conversation panel. Those are the implementation work required to make the interaction visible in the application.
