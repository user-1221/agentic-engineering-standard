# Command: /feature

End-to-end feature development from requirements to deployment.

## Registry Check

Before starting, search the AES registry for reusable components:
1. Use `aes_search` to find skills and templates matching this project's domain and stack
2. If relevant packages exist, present them to the user before constructing from scratch
3. Use `aes_install` to vendor approved packages — then build around them rather than duplicating

If the registry is unreachable or returns no results, skip this step and continue.

## Phase 1: Understand Requirements

Ask the user: What does the feature do? What data does it need? Any billing implications?

## Phase 2: Scaffold

Generate migration, API route, component, and test stubs.

## Phase 3: Implement

Write the code. Server components first, client only when interactive.

## Phase 4: Test (DO NOT SKIP)

Run unit → integration → e2e. Fix any failures before continuing.

## Phase 5: Deploy

Staging first, verify, then production with feature flag.
