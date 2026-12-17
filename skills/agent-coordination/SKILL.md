---
name: agent-coordination
description: Coordinate multiple agents safely using explicit ownership, task dependencies and review boundaries.
license: Apache-2.0
---

# Agent Coordination

1. Define the goal, inputs, permissions and acceptance tests. Break work into tasks with one owner each and explicit dependency edges.
2. Assign read-only research or disjoint file scopes; forbid concurrent writes to shared files without coordination.
3. Require each worker to return changed paths, test evidence, assumptions and unresolved issues. Treat worker output as untrusted until checked.
4. Integrate in dependency order, detect conflicting changes and run aggregate tests. Use an independent reviewer for high-impact decisions.
5. If no real subagent execution exists, perform sequential work and label it as such. Never invent agent runs or bypass approvals.
