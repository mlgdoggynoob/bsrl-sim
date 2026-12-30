---
name: Missing or broken game feature
about: Something that works in the real game but not in the sim (a super, gadget, hypercharge, area effect, ...)
labels: help wanted
---

## What doesn't work
<!-- Brawler(s), ability, what the real game does, what the sim does. Output of `python -m checks.super_audit --only <Name>` helps. -->

## Where it breaks
<!-- If known: the libg address that is a bare `ret` stub, the host function involved (engine/native/loader/*.c),
     or "unknown". The shipped libg.so is a client build: server-only code is compiled out (see
     engine/docs/OPEN_ISSUES.md and the spawnfix.c header). -->

## How to verify a fix
<!-- A live check that fires the ability and asserts its effect (damage, displacement, spawned object, status, charge consumed). -->

## Contract changes
<!-- Does the fix change the action or observation? The policy's observation is a contract with the bot: see AGENTS.md "Rules". Does fastsim/ need the same fix? -->

Changes under `engine/` are nirkt's code: keep them small and record every one in `engine/patches/*.patch` and docs/engine.md (AGENTS.md).
