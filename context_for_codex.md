# Unified Brain - Project Context

## Project Overview

Unified Brain is a local-first shared memory and context management system for AI coding agents.

The long-term vision is to allow multiple AI agents (Codex, Antigravity, Claude, GPT, Gemini, etc.) to collaborate on software projects without requiring the human to repeatedly re-explain project state, architecture decisions, completed work, or next steps.

Unified Brain is NOT intended to be an autonomous agent framework.

Unified Brain is intended to be the memory, context, and coordination layer that future agent workflows can use.

---

# Original Problem

Current AI workflows suffer from:

- Lost context between sessions
- Repeated project explanations
- Repeated architecture discussions
- Token waste from rediscovering information
- Humans acting as the communication bridge between agents

Example:

Human
↓
Explains project to Agent A

Agent A works
↓
Session ends

Human
↓
Explains everything again to Agent B

Agent B works

This does not scale.

Unified Brain attempts to solve this.

---

# Current Philosophy

The project follows several strict principles:

## Local First

Everything runs locally.

No cloud dependency.

No hosted database.

No SaaS architecture.

---

## Model Agnostic

The system must not depend on:

- GPT
- Claude
- Gemini
- Codex
- Antigravity

Any future model should be able to use Unified Brain.

---

## Human Readable

All important project state should be understandable by both:

- Humans
- AI agents

The system should avoid opaque storage formats whenever possible.

---

## Simplicity Over Complexity

Avoid:

- Vector databases
- Embeddings
- RAG systems
- Knowledge graphs
- Microservices
- Kubernetes
- MCP complexity

until there is proven need.

---

# Current Architecture

Unified Brain uses a hybrid storage model.

JSON files are the source of truth.

SQLite exists as a local query cache.

Git tracks human-readable state.

Architecture:

JSON
↓
SQLite Cache
↓
Brain API
↓
CLI
↓
Agents

---

# Current Features

## 1. Project Management

Projects can be created.

Projects can be activated.

An ACTIVE_PROJECT file determines which project is currently active.

Commands:

- project active
- project set-active

---

## 2. Session Tracking

Agents can start and end sessions.

Sessions store:

- agent name
- goal
- status
- summary
- timestamps

Purpose:

Provide historical context for future agents.

---

## 3. Task System

Tasks support:

- todo
- in_progress
- completed
- blocked

Tasks represent work items inside a project.

---

## 4. Decisions (ADR Style)

Agents can record architectural decisions.

Purpose:

Prevent future agents from re-debating previously resolved choices.

Example:

Use JSON + SQLite hybrid storage.

---

## 5. Event Logging

All significant state changes create events.

Examples:

- task created
- task updated
- project activated
- session started
- session ended

Purpose:

Provide auditability and historical traceability.

---

## 6. Status Compiler

Unified Brain generates:

status.md

and

status.json

These files summarize project state.

Purpose:

Allow agents and humans to quickly understand the project.

---

## 7. Boot Protocol

Command:

python3 brain.py boot

Purpose:

Generate an AI-friendly startup briefing.

Output includes:

- project
- goal
- active session
- current status
- recent decisions
- next priority task
- recommended action

Boot exists to help agents understand project state quickly.

---

## 8. Project Isolation

One of the most important recent upgrades.

All entities now belong to a project.

Entities include:

- sessions
- tasks
- decisions
- events

Each entity contains:

project_id

Purpose:

Prevent memory leakage between projects.

Example:

Website Builder project data should never appear in Mirai Browser.

---

## 9. Task Scoped Context

Command:

python3 brain.py task-context <task_id>

Purpose:

Reduce token waste.

Instead of reading an entire repository, agents receive:

- task information
- project information
- relevant decisions
- relevant files
- recommended action

This is currently the primary strategy for context reduction.

---

# What Has Been Proven

The following have been tested successfully:

✓ Memory persistence

✓ Session persistence

✓ Task persistence

✓ Event logging

✓ Boot generation

✓ Task prioritization

✓ Project switching

✓ Project isolation

✓ Task context generation

✓ Cold restart recovery

---

# Current Problems

## Problem 1 - Agents Still Read Too Many Files

Even after boot and task-context were introduced, agents often inspect additional files.

This increases token usage.

Current belief:

The issue is not memory.

The issue is trust.

Agents do not fully trust summaries and therefore verify information manually.

---

## Problem 2 - Human Is Still The Message Bus

Current workflow:

Agent
↓
Human
↓
Agent

The human still transports findings, reviews, and concerns.

This remains unsolved.

---

## Problem 3 - No Visual Interface

The system currently relies on CLI commands.

Examples:

python3 brain.py boot

python3 brain.py task list

python3 brain.py task-context TSK-002

This works but slows testing and exploration.

---

# Immediate Next Goal

Build a lightweight local web UI.

Not a SaaS product.

Not a cloud application.

A local control panel.

Potential stack:

- React
- Vite
- TypeScript

The UI should sit on top of the existing Brain API.

The UI should not replace the underlying architecture.

---

# UI MVP Requirements

Display:

- Active Project
- Project Goal
- Task List
- Decisions
- Recent Events
- Boot Output
- Task Context Output

Allow:

- Create Task
- Update Task Status
- Switch Active Project

Avoid:

- Authentication
- Cloud Sync
- Agent Chat
- Multi-user Support
- Analytics
- Fancy Dashboards

Goal:

Improve usability.

Not reinvent the project.

---

# Long-Term Vision

Unified Brain should eventually become:

A shared memory and coordination layer for AI agents.

Future workflow:

Agent
↓
Boot
↓
Task Context
↓
Work
↓
Update Brain
↓
Next Agent Continues

without requiring humans to repeatedly explain project context.

The primary objective is reducing friction, preserving context, and improving collaboration between AI-assisted development sessions.