# AGENTS.md

## What this is

IRIUN PC Optimizer — a Windows-only Python CLI tool that mutates real system state (services, registry, startup entries, processes, power plans). Entry point is `pc optimizer.py` (**filename contains a space — always quote it**). Features live in `modules/*.py` and get registered in the `MODULES` list near line 2889 of `pc optimizer.py`.

## Environment

- Use Python 3.11 only: `py -3.11 ...`. The machine default is 3.14, which breaks PyInstaller.
- Only third-party dependency is `psutil`; everything else is stdlib (`winreg`, `ctypes`). There is no `requirements.txt` and no lint/typecheck/test config in this folder.
- Verify changes with `py -3.11 -m py_compile "<file>"` or `py -3.11 -c "import modules.<name>"` — no test suite exists here.
- Windows-only APIs throughout; nothing runs cross-platform.

## Running

- Dev run: `py -3.11 "pc optimizer.py"` — requires admin (self-relaunches via UAC) and is fully interactive/menu-driven. Don't launch it from an agent shell expecting scriptable output; exercise individual module functions instead.
- Named-mutex singletons prevent two instances (separate mutexes for the optimizer and `--injector` mode).

## Build & release

- Build: `.\build.ps1 [-Clean]` → wraps PyInstaller with `Iriun.spec` → outputs `dist\Iriun.exe`.
- Adding a new module means editing `Iriun.spec`: add it to `hiddenimports` (the `datas` loop picks up `modules/*.py` automatically).
- Release flow: bump `version.json`, set `GITHUB_TOKEN`, then `py -3.11 publish_release.py X.Y.Z` — it builds and publishes a GitHub Release to `boppyballs-sudo/iriun`. The in-app updater (`updater.py`) polls that releases API, so version bumps must be monotonic.

## State & safety

- Applied optimizations persist to `.iriun_state/applied.json` via `modules/state_tracker.py` (`mark_applied` / `is_applied`); located next to the exe when frozen, project root in dev.
- **New mutations must go through `modules/journal.py`** (`set_service_start`, `set_registry_value`, `delete_registry_value`, `replace_file`, `disable_scheduled_task`, and the command-intercepting `run_command`). It captures original values before changing anything and powers the "Undo All Changes" fixer. Raw `sc config` / `reg add` calls are legacy — don't add more.
- Service start-type changes MUST use `journal.set_service_start` (ChangeServiceConfig API). Writing `HKLM\...\Services\<name>\Start` directly does NOT update the live SCM config until reboot — the service stays disabled in effect. Also: ctypes SCM calls need explicit restype/argtypes (64-bit HANDLE truncation silently breaks them), and services disabled while running may still fail to start with 1058/1068 until a restart.
- Journal state: `.iriun_state/journal.json`; first-capture-wins per target until reverted; revert is LIFO. Inspect with `py -3.11 -m modules.journal --pending --dry-run-revert`.
- `journal.PROTECTED_SERVICES` blocks disabling critical services (NetSetupSvc, DeviceInstall, RasMan, ...) unless `force=True`. This machine was previously broken by disabling NetSetupSvc/DeviceInstall (VPN adapters + WiFi dead).
- Functions here disable services, kill processes, and edit the registry **for real**. Never execute optimizer code paths casually on this machine; prefer dry inspection (read functions, check state file).

## Layout gotchas

- Git root is `C:\` (the entire drive), not this folder, and `pc optimizer/` itself is untracked. Do not stage/commit from here.
- Root-level `fix_*.ps1`, `check_*.ps1`, `verify_*.ps1`, `nuclear_*.ps1`, `diagnose_*.ps1` scripts are one-off machine-repair scripts, not part of the app — don't wire them into builds or imports. Same for `example/`, `gsmtc_test/` (C# scratch), and `qc` / `query` (loose service-name notes).
- All subprocess calls pass `_CREATE_NO_WINDOW = 0x08000000` so no console windows flash; keep that flag on new `subprocess` calls.
