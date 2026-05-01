# Broadway Lottery Prefiller

Semi-automatic helper for Broadway lottery entries. Each morning, opens browser
tabs for every lottery currently in its entry window with name, email, and
other fields pre-filled. You solve the CAPTCHA and click Submit on each tab.

This stays within ToS because you remain the entrant — the script is form-fill
assistance, like 1Password autofill. Full automation is intentionally avoided:
every major lottery provider prohibits bots and gates entry behind a CAPTCHA.

## Setup

```powershell
# from the repo root
.\scripts\install.ps1
copy profile.yaml.example profile.yaml
notepad profile.yaml      # fill in your details
```

Edit `shows.yaml` to enable/disable shows.

## Manual run

Double-click **`run-now.cmd`** in the repo root, or:

```powershell
.\scripts\run.ps1
```

Currently-open lotteries (that haven't already been entered today) open in a single
Chromium window with fields pre-filled. Solve each CAPTCHA, click Submit, close the window.

Useful flags (pass them to `run.ps1` or `run-now.cmd`):

| Flag | Effect |
|---|---|
| `--ignore-window` | Run regardless of the entry window (testing) |
| `--dry-run` | Prefill and close the browser immediately |
| `--force` | Re-prefill performances already in `state/opened.jsonl` |
| `--show wicked` | Single show by name or slug |
| `--only broadway_direct` | Single provider |

## Scheduled run

```powershell
.\scripts\schedule_task.ps1
```

Registers a daily Task Scheduler entry at 08:00 New York time. If the computer is off
at 8 AM, run `run-now.cmd` whenever you next sit down — the script will catch up.

## Dedup state

`state/opened.jsonl` records every (provider, performance_id) the script has prefilled,
so subsequent runs the same day skip them. To force-rerun, pass `--force` or delete the
file. Each line is a JSON record with timestamp, show, performance label, and URL.

## Layout

| File | Purpose |
|---|---|
| `shows.yaml` | List of shows with provider + optional window overrides |
| `profile.yaml` | Your name/email/zip/etc. (gitignored) |
| `src/broadway_lottery/runner.py` | Launches Playwright, dispatches to providers |
| `src/broadway_lottery/windows.py` | `is_open_now` — pure logic, unit-tested |
| `src/broadway_lottery/providers/` | One module per platform |
| `logs/` | Dated log files (gitignored) |

## Out of scope

- **TodayTix** — app-only, no web form.
- **CAPTCHA solving** — never automated. You solve them.
- **Buying winning tickets** — providers email you on a win; complete the purchase manually.

## Provider risk note

Lucky Seat's ToS calls out "automated entry devices or programs" broadly enough
that even form-fill arguably counts. Risk is low because the entries themselves
look human, but it isn't zero. If a provider stops emailing confirmations,
disable them in `shows.yaml`.
