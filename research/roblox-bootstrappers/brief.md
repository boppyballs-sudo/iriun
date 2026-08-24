# Research Brief: Roblox Bootstrapper FFlag Injection & Performance Optimization

## Question
How do Bloxstrap, Froststrap, Fishstrap, and Voidstrap inject FastFlags into Roblox and optimize performance? Extract exact source code snippets and flag values.

## Scope
### In
1. FFlag injection mechanism - ClientAppSettings.json writing, path resolution, update handling
2. Bootstrapper flow - sequence of operations from launch to Roblox start
3. Anti-stutter techniques - frame pacing, GC tuning, asset preloading, memory management, render thread flags
4. Process priority/affinity settings
5. Content modding capabilities
6. Exact flag names and values used

### Out
- General Roblox modding unrelated to these bootstrappers
- UI/launcher features not related to injection

## Repos to Research
- bloxstraplabs/bloxstrap (primary - FastFlagManager.cs, Bootstrapper.cs)
- Froststrap/Froststrap
- catb0x/Roblox-Potato-FFlags
- pizzaboxer/fishstrap (or fishstraporg/fishstrap)
- voidstrap/voidstrap (or Voidstrap/Voidstrap)

## Depth Mode: deep
## Date: 2026-08-10
