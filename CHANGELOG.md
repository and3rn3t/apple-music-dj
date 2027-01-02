# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- **"auto" storefront no longer reaches Apple** ([#192](https://github.com/and3rn3t/apple-music-dj/issues/192)): playlist health, the daily pick, cron setup and the catalog wrapper commands now resolve `auto` to a real storefront code, and the health-check cron job gets the resolved storefront too.

## [3.6.0] — 2026-12-22

### Fixed

- **Your top artists are matched to Apple's catalog again** ([#148](https://github.com/and3rn3t/apple-music-dj/issues/148)): library and recent songs rarely name an artist ID, so most top artists had none and every feature that starts from them (deep cuts, daily pick, new release radar) skipped them. The profiler now looks up the top 20 by exact name and caches the IDs in `~/.apple-music-dj/artist_ids.json` (owner-only).
- **"Not in your library" checks the whole library** ([#152](https://github.com/and3rn3t/apple-music-dj/issues/152)), up to 10,000 songs, instead of the first 500. The first profile build of a large library takes longer.
- **Likes and dislikes are really read** ([#147](https://github.com/and3rn3t/apple-music-dj/issues/147)): Apple only returns ratings for the song IDs you ask about, so the old request could come back empty. The profiler now asks about the songs it already fetched.
- **One song on several releases counts as one song** ([#151](https://github.com/and3rn3t/apple-music-dj/issues/151)): a playlist no longer holds both the single and the album version, and a song you own or disliked doesn't come back as another edition.
- **Chart albums can't end up in a song list** ([#146](https://github.com/and3rn3t/apple-music-dj/issues/146)) in trend radar, mood, refresh, era or the daily pick.
- **Playlists and playlist tracks past the first 100 are read** ([#168](https://github.com/and3rn3t/apple-music-dj/issues/168)), up to 1,000, so the duplicate-name check and refresh see all of them.
- **Refresh adds to the playlist you named** ([#154](https://github.com/and3rn3t/apple-music-dj/issues/154)): `--create` used to make a new "Refreshed" playlist. It now appends about 10 songs to `--playlist-id` and logs them. It never removes songs; the docs no longer say it can.
- **Constellation's "familiar" zone is anchored to the seed artist on every path** ([#149](https://github.com/and3rn3t/apple-music-dj/issues/149)), and artists already in your library are skipped.
- **The best songs open and peak a playlist when energies tie** ([#150](https://github.com/and3rn3t/apple-music-dj/issues/150)), instead of closing it.

### Changed

- **Constellation ranks discoveries by how many of your artists lead to them** ([#157](https://github.com/and3rn3t/apple-music-dj/issues/157)), using Apple's similar artists. Each reason names the artists that agree.
- **Track energy tells a ballad from a loud single** ([#159](https://github.com/and3rn3t/apple-music-dj/issues/159)): acoustic, piano, remix and similar title tags and the song's length now adjust the genre's energy, so sleep and mood mixes pick better from a one-genre library.

### Added

- `make eval` ([#165](https://github.com/and3rn3t/apple-music-dj/issues/165)): an offline check of recommendation quality for every strategy, compared with a saved baseline. For development only; it doesn't ship with the skill.

## [3.5.3] — 2026-12-04

### Security

- `apple_music_api.sh` and `verify_setup.sh` refuse a token containing characters a real token never has (quote, backslash, whitespace), so a bad value can't inject curl options through the auth config.
- `demo.py` passes the child processes an allowlist of environment variables instead of copying everything but `APPLE_*`.
- Concert-prep and new-release workflow docs say that creating a playlist writes to the library and needs a yes; trigger phrases in `SKILL.md` and `features.md` carry a music qualifier; troubleshooting no longer shows `sudo`.

## [3.5.2] — 2026-12-04

### Fixed

- `new_releases.sh --create-playlist` now only previews; add `--yes` (after the user confirms) to create the playlist. It used to pass `--yes` to the playlist builder itself.
- Playlist history is logged once per playlist, and constellation proximity is anchored to the seed artist.

### Changed

- Narrowed the SKILL.md trigger phrases to music-only wording, disclosed the playlist health check in the description, and declared `allowed-tools` in the frontmatter (ClawHub scan findings).

## [3.5.1] — 2026-10-26

### Fixed

- Library and recent-track listings no longer hide request errors: a failure on the first page exits non-zero, a later one warns that the results are partial, and the failed response is printed instead of a generic error.
- A playlist history that is malformed JSON or not a list is set aside as `.corrupt` (or `.corrupt.1`, … if that name is taken) instead of being overwritten, and a save refuses to proceed if the file cannot be kept. A history file that cannot be read at all (an I/O or permission error) is still treated as empty.
- `build_playlist.sh` warns when the duplicate-name check or history logging fails.

## [3.5.0] — 2026-10-24

### Added

- **A bigger demo catalog** ([#46](https://github.com/and3rn3t/apple-music-dj/issues/46)): demo mode and `demo.py serve` now run against about 250 songs by 26 artists across rock, electronic, jazz, soul, pop, hip-hop, folk, country, metal and ambient, with a fictional listener whose history spans a dozen of them, so demo playlists come out close to full length (20–30 tracks, instead of the old catalog's handful). A quiet mood such as `sleep` stays short: it only draws on ambient and classical music. The old 13-song catalog stays as `SMALL_CATALOG` for the integration tests. A demo profile built from the old catalog is rebuilt automatically, and the README replay is regenerated.
- **Clean mode** ([#109](https://github.com/and3rn3t/apple-music-dj/issues/109)): `clean_only` in `config.json` (or `--clean` on `strategy_engine.py`) keeps explicit songs (`contentRating: explicit`) out of every strategy and the daily pick. A song with a clean version (same title and artist) is swapped for it, and its `reason` says so; the rest are dropped. Every candidate track now has an `explicit` flag. The demo catalog marks a few songs explicit.
- **Remix any Apple Music playlist** ([#101](https://github.com/and3rn3t/apple-music-dj/issues/101)): `strategy_engine.py --strategy remix --playlist-url <link or pl.ID>` fetches a catalog playlist (new `apple_music_api.sh catalog-playlist`), keeps the tracks that fit your taste and swaps the rest for the same artist's better fit, a similar artist, or more from an artist you're keeping. The JSON says how much you'd keep ("14 of 50") and each swap's `reason`.
- **`--minutes N`** ([#105](https://github.com/and3rn3t/apple-music-dj/issues/105)): build any strategy for a running time instead of a track count; the playlist lands within about a minute of it and keeps its energy arc. The JSON reports the real `duration_minutes`; every track now carries `duration_ms`.
- **Likes and dislikes steer playlists** ([#64](https://github.com/and3rn3t/apple-music-dj/issues/64)): ratings now act on the artist and genres around a song, not only that one song. Two dislikes for an artist (and no likes) leave them out of every strategy and the daily pick. An artist you play a lot is only scored down, so one bad run can't erase them. Liked artists and genres get a small capped boost. The counts live in the profile's new `rating_signals`: `feedback.py` updates them on each rating and `taste_profiler.py` rebuilds them from your Apple Music ratings, looking up at most 25 songs. Each rated song keeps its own artist and genres, so clearing a rating removes exactly what it added. In a blend both listeners' ratings count. Boosted tracks say why in their `reason`, and the playlist JSON lists affected artists under `steered_by_ratings`.
- **`config.json` preferences are honoured:** `excluded_artists` and `preferred_genres` were read into the config but never used. Every strategy and the daily pick now drop excluded artists and give preferred genres a small boost. A new `avoid_repeat_days` key (default 30, `0` to turn off) skips tracks from playlists the DJ created recently. Documented in `references/playlist-strategies.md`.
- CLI entry-point tests for daily picks, listening insights and the demo, including year limits and refusal of account paths, authentication and cron setup in demo mode.
- **Token-renewal reminder in the daily drop:** when the developer token is close to expiry or the user token is getting old, `daily_pick.py daily` adds the warning to the day's pick message, so a scheduled job surfaces it where you'll see it instead of only in its log.
- **Year-in-review caption:** `listening_insights.py year-review` adds a ready-to-post `caption` ("My 2025 on Apple Music: 500 hours of music, #1 artist …"), leaving out whatever is unknown.

### Changed

- **`strategy_engine.py` is split** ([#111](https://github.com/and3rn3t/apple-music-dj/issues/111)): each strategy now has its own module in `scripts/strategies/`, with the scoring constants, sequencing and candidate helpers in shared modules. The CLI and every documented command are unchanged, and the old names are still importable from `strategy_engine`. `daily_pick.py` shares `TASTE_WEIGHT`.
- **One helper runs sibling scripts** ([#112](https://github.com/and3rn3t/apple-music-dj/issues/112)): `_common.run_script` replaces the ad-hoc `subprocess` calls in `call_api`, `strategy_engine.py` and `playlist_health.py`.
- **More checks in CI:** every `apple_music_api.sh` command and the other shell scripts run against the mock ([#113](https://github.com/and3rn3t/apple-music-dj/issues/113)), the coverage floor is 90% ([#114](https://github.com/and3rn3t/apple-music-dj/issues/114)), and `scripts/` is type-checked with a pinned mypy ([#115](https://github.com/and3rn3t/apple-music-dj/issues/115)).
- **Taste profile weighs where a track came from.** `taste_profiler.py` used to count every track once, so Apple's recommendations shaped your "taste" as much as what you actually play. Each source now has a weight (heavy rotation 3, loved 2.5, recently played 2, recently added 1.5, library 1, recommendations 0.25); loved library songs now lift their artist, genres and decade; a track's weight is split across its genres so "Rock" next to "Alternative" isn't counted twice. The variety score is now the normalized entropy of the weighted artist mix (0 = one artist, 1 = an even spread), and the mainstream score is the share of your listening that goes to charting artists. The profile's fields are unchanged (`count` is still the raw count; only `weight` / `play_weight` and the two scores move), but **the first taste-drift report after upgrading will show a one-time jump** as the old and new weighting are compared.
- **Genre matching knows far more of Apple's genres** (about 30 → 90 listed, plus a fallback): an unlisted genre takes the energy and family of the listed genre its name ends with ("Garage Rock" → Rock, "Underground Rap" → Hip-Hop/Rap), so energy arcs and mood energy no longer flatten to 0.5. A sub-genre now counts as closer than a family match (0.75: "Hard Rock" vs "Rock"), and constellation treats sub-genres of your genres as familiar. New latin and caribbean/african families.
- **Scoring weighs how much you play a genre:** a new `taste_affinity` scales a genre match by that genre's share of your listening, so a genre at 2% of it no longer counts as much as your top one. Used by mood, trend, similar, era, blend and the daily pick.
- **Mood mixes: right energy, your genres:** tracks far from the mood's energy are dropped again instead of padding a short list. A sleep mix padded with Dance tracks was worse than a shorter one, which the new curation-quality test showed. A track now qualifies through one of *your* genres as well as the mood's, so a jazz fan's sleep mix can be quiet jazz and a rock fan's workout loud rock, as the strategy guide always described.
- **Curation-quality test** (`tests/test_curation_quality.py`): runs every strategy against a synthetic 18-artist catalog with a fixed seed and checks length, artist and album spread, exclusions, repeatability, and each strategy's own promise (sleep is quiet and descends, constellation fans out, blend stays balanced). Change a weight and it tells you whether playlists got worse.
- **All scoring weights are named in one place:** a constants block at the top of `strategy_engine.py` (and of `daily_pick.py`) instead of numbers scattered through each strategy. Every strategy takes an optional `rng`, so a run can be repeated exactly (for tests; not a CLI flag).
- **Scoring fixes across the strategies:**
  - **Deep cuts:** max 3 tracks per artist. The first artist's discography could fill the whole playlist before. The track-position bonus is capped at 0.15 (track 25 used to add +0.83). Live, remix, demo and other alternate takes, live albums, compilations and the same song on a deluxe edition are skipped. Artists you play more score higher.
  - **Mood:** the mood's energy level is now used. It was defined but never read, so a sleep mix could pick up a loud track from a mood-adjacent genre. Score = 0.5 × mood-genre match + 0.35 × energy fit + 0.15 × taste match, and tracks far from the target energy rank last. Max 3 tracks per artist.
  - **Constellation** ([#61](https://github.com/and3rn3t/apple-music-dj/issues/61)): finds neighbours through Apple's similar artists, falling back to text search only when there are none. A short zone is backfilled so the playlist reaches its length.
  - **Trend radar:** rank weight is relative to the chart's length (longer charts used to give negative weights); max 3 tracks per artist.
  - **Refresh:** "new from" an artist really uses their newest albums; max 3 tracks per artist.
  - **Daily pick:** never picks a song you disliked. Taste match (+0.3) now counts and the random term is halved to 0.15, so a track in your genres beats one outside them.
  - **Compatibility:** era overlap is weighted by how much you listen to each decade, not just whether a decade appears in both lists.
  - Genre adjacency lives once in `_common.py` instead of two copies.
  - **Playlists reach their length more reliably:** picking now applies the 2-per-album cap (sequencing used to drop the extra tracks afterwards); deep cuts keep scanning artists until the capped, filtered candidates can fill the list; trend radar never returns more tracks than asked for; constellation at 1–2 tracks no longer returns almost a whole zone. Non-Latin song titles are no longer treated as duplicates of each other, and preferred genres now also rank constellation picks and the daily pick.

- **Docs-only PRs get a quick CI run:** a PR that only touches `*.md`, `assets/`, `LICENSE` or issue templates runs just the tests that read docs and assets, on one Python version, instead of lint and the five-job matrix. A **CI result** check sums up every run and is the one to require in branch protection. `tests/test_ci_workflow.py` checks which PRs take the short path and that the docs job lists every test that reads docs.
- **CI:** a new push to a PR cancels that PR's previous test run; lint and test jobs have timeouts; the macOS job (the slowest by ~4×) runs the tests in parallel with `pytest-xdist`; every job prints its 15 slowest tests; ruff is pinned to the pre-commit version; dev dependencies come from `pyproject.toml`'s `[dev]` extra instead of a separate list. `make test-fast` runs the suite in parallel locally.
- **CI tools pinned in one place:** ruff and ShellCheck are pinned in the `[dev]` extra (ShellCheck via `shellcheck-py`), so `make ci`, the PR lint job and pre-commit all run the same versions, and a test fails if those pins drift from `.pre-commit-config.yaml`. CI now tests Python 3.13 as well, matching the classifiers. The ClawHub release check runs the full lint and coverage gate instead of a bare test run.

- **Spotify import in the ClawHub listing:** surface the import workflow in the opening skill and package descriptions.
- **Python 3.11 is now the minimum** ([#65](https://github.com/and3rn3t/apple-music-dj/issues/65)): 3.10 reached end of life in October 2026. Every script's version guard, `verify_setup.sh`, `pyproject.toml` and the CI matrix (now 3.11, 3.12, 3.14 and 3.15, plus macOS) say 3.11.
- **Docs brought up to date:** SKILL.md's Scripts table lists every script (it was missing `strategy_engine.py`, `playlist_health.py` and `setup_cron.py`); README's project tree includes the Spotify import guide, assets and tests; `references/api-reference.md` names the wrapper command for each endpoint and covers artist detail, album tracks, library playlists and removing playlist tracks; the PR template and CONTRIBUTING point contributors at `make ci` and the mock API.
- **Leaner SKILL.md** ([#63](https://github.com/and3rn3t/apple-music-dj/issues/63)): the body is down from ~709 to under 500 lines (the Agent Skills guideline), so less is loaded every time the skill triggers. Feature detail, scheduled-job details, worked examples and the architecture diagram moved to `references/features.md`, `automation.md`, `examples.md` and `architecture.md`, listed in SKILL.md's Reference Files table. Every safety and confirm-first rule stays in SKILL.md.
- **Faster test suite** (~104 s → ~40 s locally): the mock API and `setup_auth.py`'s sign-in server stop in ~50 ms instead of up to 0.5 s (a shorter `serve_forever` poll), the integration tests build the taste profile once per module and copy it into each test, and the 429 retry test stubs `sleep` (now also checking the 1 s / 2 s backoff) instead of waiting 3 s.
- **Mermaid diagrams in the docs:** the architecture flow, Constellation zones and the playlist arc are Mermaid instead of ASCII art, and new diagrams cover the `setup_auth.py` sign-in, which token a 401/403 points at, the cron confirm flow, the energy arcs, the release pipeline and README's request flow.
- **Doc-drift tests** (`tests/test_docs.py`, also run by `make audit`): fail when a script or reference is missing from SKILL.md or README's tree, a link or path is broken, a documented `--flag` doesn't exist, an `apple_music_api.sh` command is missing from the API reference, the README's Python badge disagrees with CI, SKILL.md's body reaches 500 lines, or `references/automation.md` disagrees with `setup_cron.py`'s schedules. `references/api-reference.md` now spells out the full `replay-milestones` and `unrate` commands.

### Removed

- **Python 3.10 support.** Scripts now stop with "Python 3.11+ is required" on 3.10.

### Fixed

- **A stalled request no longer leaves your tokens in `$TMPDIR`** ([#60](https://github.com/and3rn3t/apple-music-dj/issues/60)): `apple_music_api.sh` had no curl timeout, and the Python scripts ended a hung call with SIGKILL, which bash can't trap, so the temp file holding both tokens stayed behind. curl now has connect and total timeouts that fit inside the retry budget, and a stuck call is ended with SIGTERM (to the whole process group) before SIGKILL so the cleanup runs.
- **Bad input files are reported, not crashed on** ([#62](https://github.com/and3rn3t/apple-music-dj/issues/62)): `taste_card.py --data` refuses valid JSON that isn't an object, and `playlist_history.py log` reports an unreadable `--track-ids-file`, each with an `ERROR:` line instead of a traceback.
- **`playlist_health.py` no longer reports a failed fix as done:** a failing `build_playlist.sh` call used to be listed as "Removed …" or "Added replacement"; it now warns with the script's error.
- **`build_playlist.sh` on an empty song-ID file** gave an arithmetic error instead of "No song IDs".
- **`demo.py serve` and the `setup_auth.py` sign-in page could stall ~35 s on macOS before starting:** Python's `HTTPServer` does a reverse-DNS lookup of 127.0.0.1 (`socket.getfqdn`) when it binds, and on some macOS setups that lookup times out. Both local servers now skip it. This was also most of the macOS CI job's time.
- **`pip install -e ".[dev]"` works again:** setuptools' automatic package discovery found `scripts/`, `tests/`, `assets/` … and refused to build; `pyproject.toml` now declares no packages (the scripts run in place).
- **Scheduled-job schedules in SKILL.md were wrong.** They said the weekly mix runs Sundays and merges Trend Radar with Constellation, new releases run daily, and the health check weekly. `setup_cron.py` actually runs the weekly mix (Trend Radar only) on Mondays at 7:00, new releases on Wednesdays, the daily drop at 8:30 and the health check monthly. `references/automation.md` now lists each job's schedule and exact command from the code.
- **Compatibility scores were deflated, worst for varied taste** ([#59](https://github.com/and3rn3t/apple-music-dj/issues/59)). The genre score counted each genre's weight twice, so a profile compared with itself scored 75% ("Strong alignment"), a listener spread over ten genres matched themselves at 0.2, and Muse came out as a 32% "Stretch pick" for someone whose top genres are Alternative and Rock. Profile and blend comparisons now use a weighted overlap of the two genre mixes (identical = 100%, half credit within a genre family, same score in both directions). Artist compatibility now scores how much the listener likes each of the artist's genres relative to their top genre, so Muse lands at 77% "Strong overlap". Expect higher scores across the board for listeners with varied taste.
- **Year-in-review card showed 0 hours and "Unknown" for everything.** `listening_insights.py year-review` nested its Replay numbers under `replay_data`, while `taste_card.py --mode year-review` read top-level fields, so a card made from real output lost the hours, #1 artist, top genre and top songs. The review now also emits `total_minutes`, `top_artist`, `top_genre` and `top_songs` (`replay_data` is unchanged). Without Replay for that year the card shows "—" for hours instead of 0, and takes the top artist and genre from the current profile, labelled "(now)" on the card and in the caption ("My Apple Music taste right now: …") so they are never passed off as that year's. A test now feeds real `year-review` output into the card.

## [3.4.1] — 2026-10-12

### Added

- **Use with Claude Code** section in the README: clone into `~/.claude/skills/` and the skill loads like any other Agent Skill.

### Changed

- **Shorter `description`** (950 characters, down from 1,660) so it fits the Agent Skills limit of 1,024 that Claude-side validators and community skill lists enforce. It keeps every trigger phrase the listing tests check for, and a new test holds it under the limit.

## [3.4.0] — 2026-10-11

### Added

- **Taste codes: blend with a friend without swapping files.** `python3 scripts/share_code.py make` prints a short `amdj1:…` code (about 200 characters) built from the same ID-free data as a taste snapshot: artist names, genre and decade weights and a few scores. `share_code.py show <code>` lists exactly what a code contains. `strategy_engine.py --strategy blend` and `compatibility.py profile` now accept a code anywhere they took a profile path (`--profile-b <code>`). The friend's top artists are looked up in the catalog by name (an exact-name match only, up to 8 lookups), and a blend from a code does not use their loved tracks or dislikes, because a code carries no song IDs. Codes from other people are untrusted input: length- and decompression-capped, shape-checked (anything beyond the known fields is ignored, extra data after the end is refused), and every string is cleaned of control and invisible characters and shortened before use. `share_code.py` makes no network calls and writes no files.
- **Animated demo in the README** (`assets/demo-tour.svg`): a terminal replay of the real `demo.py tour` output (taste card, songs like Radiohead, a 90s throwback, a daily pick, a compatibility score). It plays on GitHub, shows a still when the viewer prefers reduced motion, and is regenerated with `make demo-svg`.
- **"Moving from Spotify?" section** in the README, `references/spotify-import.md` (how to get a playlist out of Spotify, what exact / fuzzy / unmatched mean, limits) and `assets/sample-spotify-export.csv` to try the importer with no account.
- **Pre-publish self-audit** (`make audit`): runs the trust, listing and packaging checks, lists the published files that changed since the last tag and prints a review prompt covering ClawHub's concerns. `CONTRIBUTING.md` makes it step 0 of a release.
- `tests/test_trust_claims.py` now also checks that every `/v1/me/...` endpoint the scripts call is listed in `SKILL.md`'s read and write tables.

### Changed

- **Frontmatter now follows the OpenClaw and ClawHub spec.** `os: [darwin, linux]` replaces
  `platforms`, which neither reads, so the skill is now actually limited to macOS and Linux.
  `emoji` and `homepage` move under `metadata.openclaw`, where the Skills UI looks for them, and
  an `install` entry offers `jq` through Homebrew on macOS. `minVersion` and `permissions` are
  gone: nothing read them, so they gated nothing. Script commands in `SKILL.md` use
  `{baseDir}/scripts/…`, so they work whatever the agent's working directory is. `clawhub.json`
  now lists all nine env vars and `os`. `tests/test_openclaw_metadata.py` (part of `make audit`)
  keeps all of this in place, starting with the frontmatter parsing as YAML.
- **Relicensed from MIT to MIT-0** (MIT No Attribution), the license ClawHub publishes every skill
  under, so the repository and the ClawHub package carry the same terms.

### Fixed

- **Four read endpoints were missing from the privacy tables**: `/v1/me/recent/played` (`apple_music_api.sh recent-played`), `/v1/me/ratings/{type}` (albums, playlists and music videos), `/v1/me/library/artists` and `/v1/me/music-summaries/milestones`. All are read-only; found by the new endpoint check, which now matches documented paths exactly.

## [3.3.1] — 2026-10-11

### Changed

- The privacy section lists the two stored files it had missed (`storefront.cache`, the optional `config.json`) and says plainly that tokens reach `curl` through a short-lived owner-only temp file that is deleted on exit.
- `CODE_OF_CONDUCT.md` has a real enforcement contact instead of a placeholder.
- Released versions in this changelog now carry their release dates (3.2.0–3.3.0 still said "Unreleased").

### Added

- `tests/test_trust_claims.py` keeps `SKILL.md`'s claims true: scripts may only contact `api.music.apple.com` (plus MusicKit JS for the local sign-in page and loopback test hooks), no `eval`/`sudo`/piped installers/`shell=True`, and every `APPLE_*` variable and every file under `~/.apple-music-dj/` must be documented.
- The same test file checks, from the script itself, that every `apple_music_api.sh` command that writes to the account calls `_confirm`, so a new write command can't skip `--yes`. `test_listing.py` fails if a released changelog section has no date.

## [3.3.0] — 2026-10-11

Easier to try, easier to set up.

### Added

- **Demo mode — try it with no account or tokens.** `python3 scripts/demo.py tour` runs the real scripts against a fictional listener and a small sample catalog served on `127.0.0.1` for the length of the command: Taste DNA card, a "songs like" playlist, a decade throwback, a daily pick and a compatibility score. `demo.py run <script> [args]` runs any skill script the same way (`DEMO_PROFILE` stands for the demo profile). The sandbox gets its own `HOME` (`~/.apple-music-dj-demo/`), placeholder tokens and no real `APPLE_*` variables; `setup_cron.py`, `setup_auth.py` and paths into the real `~/.apple-music-dj/` are refused. `demo.py reset` removes the demo data. The mock API moved from `tests/mock_api.py` (now a re-export) to `scripts/demo.py` so it ships.
- **One-step token setup.** `python3 scripts/setup_auth.py` signs the developer token from your MusicKit key (or reuses a valid one), opens a local page where you sign in with Apple, and prints both `export` lines (`--env-file PATH` writes them `0600` instead). The page is served on `127.0.0.1` at a random path, refuses foreign `Host` and cross-origin requests, and stops once the token arrives. `setup_auth.py status` shows how long each token has left.
- **User-token age warning.** The user token carries no expiry, so the skill records when it first saw it (by a 16-hex-digit SHA-256 fingerprint, never the token) and the profiler and `verify_setup.sh` warn as it nears the ~6 months these last.
- `ROADMAP.md` (not shipped).

### Changed

- **Listing:** README links point to openclaw.ai / clawhub.ai (was openclaw.dev), the install command is `openclaw skills install apple-music-dj` (plus "start a new session"), a "Try it first" section and a "What it can change" safety table are near the top, stale "5 strategies" counts are fixed, and `clawhub.json` carries the same tags as `SKILL.md` (plus `music-discovery`, `spotify-import`, `demo`).
- `SKILL.md` tells the agent to offer the demo when tokens are missing and to have the user run `setup_auth.py` in their own terminal; the description mentions the demo and adds "set up Apple Music tokens" and "try the demo" triggers.
- Missing- or expired-token messages now point to `setup_auth.py` (and the demo) instead of the manual steps; `troubleshooting.md` no longer shows a wrong `generate_dev_token.py` invocation.
- `generate_dev_token.py` exposes `make_dev_token()` for reuse; its CLI is unchanged.
- **The Apple tokens are no longer hard requirements in the skill metadata.** They move from `requires.env` to `metadata.openclaw.envVars` with `required: false` (ClawHub's documented form for optional variables), so OpenClaw loads the skill before setup and the agent can offer the demo. Scripts still check for the tokens at run time. All other `APPLE_*` variables the scripts read are now declared there too, with descriptions; `clawhub.json` mirrors the change.

## [3.2.5] — 2026-10-11

### Security

ClawHub's review of 3.2.4 said some account-changing commands could "directly alter playlists or ratings without an enforced confirmation step". Fair: the safeguards lived in the callers.

- **`apple_music_api.sh` now enforces confirmation itself.** `create-playlist`, `add-to-playlist`, `remove-from-playlist`, `add-to-library`, `favorite`, `rate` and `unrate` only print `WOULD …` and exit 3 unless `--yes` is passed. The scripts that already gate their own writes (`--create`, `--yes`, `--apply`, `--confirm`) pass it after that gate.
- **`build_playlist.sh create|refresh|remove` also preview** unless `--yes` is the last argument (its callers pass it after their own gates), so the helper is no longer a way around the wrapper check.
- **`feedback.py like|dislike|clear` previews by default** and needs `--yes` to rate songs or touch the profile; a preview needs no credentials.
- **`weekly-mix` is now opt-in** (`setup_cron.py install --jobs weekly-mix`). It is the one scheduled job that writes to your library unattended; a plain `install` now schedules only the report-only jobs. Existing crontab entries are untouched.

### Changed

- SKILL.md now lists the optional requirements (`APPLE_MUSIC_STOREFRONT`, `crontab`, the `.p8` key variables and PyJWT for `generate_dev_token.py`) and notes ClawHub's MIT-0 distribution.

## [3.2.4] — 2026-10-11

### Security

Hardening from the ClawHub review of 3.2.3 (whose verdict flipped between Pass and Review on identical code; these are the points that were fair):

- **`playlist_health.py fix --apply`** replaces `--auto`: `fix` only previews (`WOULD remove …`) unless `--apply` is given, and "auto" read as "unattended". It removes duplicate copies and *adds* a replacement for each unavailable track (the unavailable entry itself stays); its messages now say exactly that. The old `--auto` still works as a hidden alias, and the result keeps the legacy `auto_applied` key beside the new `applied`.
- **Clearer disclosure** in `SKILL.md`: editing an existing playlist can *remove tracks* (`fix --apply`, `build_playlist.sh refresh|remove`); it is listed in the "data written to your account" table and in the At a glance safety note, the scheduled health check is stated to be report-only, and ratings are only written on the user's explicit say-so.
- **`verify_setup.sh` cleans up its token temp file on interrupt** (Ctrl-C / `kill`) and honors the same loopback-only `APPLE_MUSIC_API_BASE` test hook as the API wrapper, so it is now tested end to end.
- The API wrapper's cleanup names its exact temp-file kinds instead of a broad `am_*` pattern.
- Docs no longer suggest `rm -rf ~/.apple-music-dj/`: they say to list the folder first and delete it deliberately (and that an agent must never do it unprompted); the troubleshooting guide removes only the cached profile.

## [3.2.3] — 2026-10-11

### Security

Follow-up to the ClawHub audit of 3.2.2, which flagged that a documented workflow could write to the account without the confirmation the skill promises:

- **`concert_prep.sh` now previews by default**: it prints the proposed playlist (name, description, track list) as JSON and writes nothing; `--create` is required to build it (the flag can go anywhere). Previously it created the playlist unconditionally. `SKILL.md` tells the agent to show the preview and re-run with `--create` only after a yes. The preview reports `name_exists`, and `--create` on a taken name reports `created: false` with a `skipped_reason` instead of claiming success (the builder skips such playlists quietly).
- **"Nothing is written by default" is now tested** across every write-capable entry point (concert prep, similar/era/trend strategies, gap analysis, playlist health fix, new releases, playlist import, cron install).
- `SKILL.md` is explicit that scheduled jobs run unattended (installing one is the approval), instead of implying every write is confirmed per run.

### Fixed

- **Two default cron jobs never worked since v3.0**: `new-releases` passed the storefront where `new_releases.sh` expects `<profile.json> <storefront>` (it exited 1), and `daily-drop` passed `--profile` to `daily_pick.py`, which takes positional `<profile.json> <storefront>` (it exited 2). Cron only writes to a log, so both failed silently. Both now run, and a new test executes every default job's real command.

## [3.2.2] — 2026-10-11

### Changed

- **Clearer ClawHub listing**: the `SKILL.md` description now opens with a short pitch before the trigger list (the page cuts the summary off after a few sentences), keeps every trigger phrase, and adds "more like" and "how has my taste changed". New tags `listening-history`, `taste-profile` and `playlist-import`.
- **"At a glance" section at the top of `SKILL.md`** (what it does, things to say, what it needs, the safety model), and an intro that no longer says it "writes everything directly" to your library.
- **README samples** replace the "coming soon" placeholder: a sample Taste DNA card (`assets/sample-taste-card.svg`), a "songs like" playlist and a taste-drift report, generated by the real scripts from a fictional profile / demo catalog.

### Added

- `tests/test_listing.py` guards the listing: version agreement across `pyproject.toml`, `SKILL.md` and `clawhub.json`, a crisp description opening, no dropped trigger phrases, valid README images, and no flagged `--seed <value>` pattern in shipped docs.

## [3.2.1] — 2026-10-11

### Security

Follow-up to the ClawHub audit of 3.2.0:

- **Cron install now requires confirmation, enforced in code** (`setup_cron.py`): `install --dry-run` prints the exact crontab lines plus a digest, and `install` only proceeds with `--confirm <digest>`. A bare `install` changes nothing and exits 2; a digest only matches the exact lines it was printed for. Previously the review step was only a documented instruction.

### Changed

- **Renamed the "seed" strategy to "similar"**: `--strategy similar --similar-to "<artist or song>" [--similar-type artist|song]`. A security scanner read the old flag example in `SKILL.md` as a crypto seed phrase passed on the command line. The 3.2.0 spellings (the `seed` strategy name and the old seed flags) still work as hidden aliases and playlists are now logged with strategy `similar`.

## [3.2.0] — 2026-10-11

### Added

- **Similar strategy** (shipped as "seed", renamed in 3.2.1) — songs like an artist or song, via similar artists and the user's taste
- **Era strategy** — `--strategy era --decade 90s`: a throwback built from the user's own artists (defaults to their top era)
- **Blend strategy** — `--strategy blend --profile-b other.json`: one playlist for two listeners, capped at 60% from either, with a compatibility score
- **Taste drift** — `taste_profiler.py` now saves a compact dated snapshot per fresh build (`~/.apple-music-dj/snapshots/`, last 52, no song IDs; skip with `--no-snapshot`); new `taste_drift.py` reports rising/falling genres, new top artists, era shift, score changes and archetype change; drift card via `taste_card.py --mode drift`; opt-in `monthly-drift` cron job
- **Playlist import** — `import_playlist.py` rebuilds a playlist from a CSV (ISRC or title + artist) or text file; ISRC first, then strict title + artist matching, with a match report
- **Feedback** — `feedback.py like|dislike|clear|info` rates songs in Apple Music (by ID or playlist position) and updates the cached profile
- `--favorite` (with `--create`) adds a generated playlist's tracks to Apple Music favorites
- `gap-analysis --add-missing N` previews adding the newest N missing albums to the library; `--yes` is required to write
- Profile signals from recently added library items and recent radio-station titles (`recently_added_artists`, `station_genres`)
- New `apple_music_api.sh` commands: `similar-artists`, `songs-by-isrc`, `recently-added`, `recent-stations`, `add-to-library`, `favorite`, `rate`, `unrate`
- Real energy-arc sequencing: `sequence_tracks(arc=wave|ascending|descending|none)` driven by a shared `GENRE_ENERGY` map; moods pick their arc
- Local mock Apple Music API (`tests/mock_api.py`) and end-to-end tests that run the real scripts against it; `APPLE_MUSIC_API_BASE` (loopback addresses only) points the wrapper at it
- Ruff lint config (`[tool.ruff]`), `make ruff`, and lint + ShellCheck jobs in CI and pre-commit
- pip caching in CI

### Security

Addresses the ClawHub security audit of v3.1.0:

- **Cron injection** (`setup_cron.py`): `--profile`, `--log-dir`, `--python`, `--storefront` and `--jobs` are now validated (no newlines/control characters/`%`; `--python` must be an executable file; storefront must be a two-letter code), the log path is shell-quoted like every other value, and a line containing a newline or `%` is refused. Jobs run under `umask 077`. New `install --dry-run` prints the exact crontab lines without installing anything.
- **Cron logs readable by other users**: log directories are created `0700` and log files `0600` *before* cron writes to them; symlinked or foreign-owned log directories/files and directories other users can write to are rejected.
- **Symlink / ownership safety for every write**: `write_private()` opens without truncating and with `O_NOFOLLOW`, and only truncates after `fstat` confirms a regular file you own — a symlinked `--output` (or a file owned by someone else) is refused instead of clobbered. `/dev/stdout`-style stream devices still work.
- **`--jobs` handling in `setup_cron.py`**: an explicit empty value (`--jobs ''`, `,`) used to fall back to *all* default jobs — and `remove` removed every job. It is now rejected, and unknown job names are rejected up front.
- **Profiles written with loose permissions**: `os.open(..., 0o600)` only applies to newly created files, and the profiler's cache-hit `--output` path used a plain `write_text`. All writers now go through `write_private()`, which enforces `0600` on existing files too and creates directories `0700`; `~/.apple-music-dj/` is tightened to `0700`.

### Changed

- **Minimum Python is now 3.10** (3.9 is end-of-life); CI tests 3.10, 3.12 and 3.14
- Loosened the `cryptography` pin to `>=50,<51` so patch releases no longer need a dependency PR
- `infer_energy_profile` now reads the shared `GENRE_ENERGY` map (same results as before)

### Fixed

- `apple_music_api.sh`: URLs containing `[` `]` (e.g. `replay-summary <year>` → `filter[year]=`) failed with curl's "bad range" error — curl now runs with `-g`
- `apple_music_api.sh`: on bash 4+/5 (Linux, Homebrew bash) every API call aborted with `tmpfile: unbound variable` because `RETURN` traps stay armed after their function returns; one helper's trap also replaced another's, leaving the token-bearing curl config in `$TMPDIR`. Temp files are now removed explicitly after each call, with `EXIT`/`INT`/`TERM` traps as a backstop that removes by a PID-tagged name pattern (no registry to race against a signal); curl runs under `wait`, so Ctrl-C/TERM acts immediately, kills curl, and exits 130/143 instead of waiting out the request (this also fixes `add-to-playlist` / `remove-from-playlist` aborting after succeeding)
- `refresh` no longer suggests songs already in the library (`--include-library` opts back in)

### Removed

- Unused imports and dead assignments found by Ruff
- Placeholder Lighthouse workflow and duplicate Markdown issue templates (the YAML forms remain)

## [3.1.0] — 2026-03-02

### Added

- **Python 3.9+ compatibility** — removed `X | Y` union syntax, works on 3.9, 3.11, and 3.13
- **Genre filter** — `filter_generic_genres()` strips generic "Music" tag from taste data
- **Token expiry warning** — `check_token_expiry()` warns when dev token is near expiration
- **Playlist deduplication** — playlist health checker detects and removes duplicate tracks
- **Storefront auto-detection** — `get_storefront()` resolves storefront from env, cache, or API
- **verify_setup overhaul** — improved output, token validation, and connectivity checks
- **Playlist history** — `playlist_history.py` tracks created playlists with freshness checking
- **clawhub.json** — skill metadata for OpenClaw skill registry
- **Test coverage to 87%** — 431 tests across 12 modules (up from 156 tests / 5 modules)
- **New test suites** — `generate_dev_token`, `playlist_health`, `playlist_history`, `setup_cron`
- **GitHub Actions CI** — Python 3.9/3.11/3.13 matrix with 80% coverage gate
- **Makefile** — `make test`, `make coverage`, `make coverage-html` commands
- **`.env.example`** — template for required environment variables

### Changed

- **README.md** — full rewrite with badges, feature list, quick start, and development section
- **pyproject.toml** — added classifiers, project URLs, `pytest-cov` dev dependency
- **CONTRIBUTING.md** — updated Python version requirement to 3.9+
- **`.gitignore`** — expanded to cover `coverage_html/`, `node_modules/`, `.coverage`

## [3.0.0] — 2026-02-24

### Added

- **Taste DNA Card** — shareable SVG/text visual of listener identity and archetype (`taste_card.py`)
- **Compatibility Score** — taste match percentage against any artist or another user (`compatibility.py`)
- **Listening Insights** — timeline, streaks, milestones, and year-in-review (`listening_insights.py`)
- **Catalog Gap Analysis** — find missing albums from favorite artists (`catalog_explorer.py`)
- **Album Deep Dive** — track-by-track breakdown with singles vs deep cuts (`catalog_explorer.py`)
- **Artist Rabbit Hole** — chain exploration from one artist outward (`catalog_explorer.py`)
- **Daily Song Drop** — one perfect track per day with rationale (`daily_pick.py`)
- **What Should I Listen To Right Now?** — time-of-day-aware instant pick (`daily_pick.py`)
- **Concert Prep Playlist** — top songs + deep cuts for upcoming shows (`concert_prep.sh`)
- **New Release Radar** — personalized scan of new releases (`new_releases.sh`)
- **Shared module** — `_common.py` with `call_api`, `load_profile`, `require_env_tokens`, search helpers
- **Test suite** — 156 pytest unit tests across 5 modules (taste_profiler, compatibility, daily_pick, taste_card, _common)
- **pyproject.toml** — project metadata, pytest config, Python 3.10+ requirement
- **Skill icon** — SVG icon for OpenClaw skill listing
- New API commands: `artist-detail`, `album-tracks`, `song-detail`, `library-playlists` in `apple_music_api.sh`
- Exponential backoff retry logic (429 rate limit handling) in `apple_music_api.sh`
- Heavy rotation and recommendations track extraction in taste profiler
- Library song IDs extraction (with catalog ID preference) in taste profiler
- Cron support for daily song drops and new release watch
- 12 new trigger phrases in SKILL.md

### Changed

- **SKILL.md** — version bumped to 3.0.0, expanded with all engagement features
- `taste_profiler.py` — `call_api()` now accepts `raw=True` for non-JSON outputs
- `taste_profiler.py` — fixed `detect_storefront()` to use raw API mode
- Cache TTL documented as 7-day (was incorrectly stated as 24h)
- Artist repeat gap corrected to 5 tracks (was documented as 4)
- CLI flags updated: `--cache` + `--max-age 0` replaces `--force-refresh`
- Python minimum version updated to 3.10+ (uses `X | Y` union type syntax)
- CONTRIBUTING.md updated with test instructions and corrected Python version

### Fixed — Code Quality (30 issues)

- Extracted shared `_common.py` module — eliminated duplicated API/profile code across 5 scripts
- `score_candidate()` now accepts `rng` as keyword argument (was positional-only, caused crash)
- `genre_evolution` in `extract_replay_highlights()` used wrong data field
- Hardcoded year 2026 replaced with dynamic `datetime.now().year`
- Double-seeded RNG in `cmd_daily` — seeded `random.Random` was passed correctly
- `KeyError` → `.get()` protection across all scripts
- Progress indicators added (stderr) for long-running API operations
- `while read` loops replaced unsafe `for` loops in bash scripts (whitespace safety)
- `grep -qxF` for exact dedup matching in `concert_prep.sh`

### Fixed — Error Handling (25 issues)

- `call_api` propagates stderr from failed API calls
- `score_candidate` signature crash on missing keyword arg
- `build_playlist.sh` checks return codes from API calls
- Environment variable validation via `require_env_tokens()` before any API usage
- Network error detection and user-friendly messages
- Year validation (2015–current) in listening insights
- `JSONDecodeError` reports line/column only (no content leak)

### Fixed — Security (15 issues)

- Tokens passed via `curl -K` config files instead of CLI arguments (prevents `ps aux` exposure)
- Token echo truncated to first 20 chars in verify_setup
- File permissions set to `0o600` for all generated files (cache, cards, config)
- `$TMPDIR` used for temporary files instead of predictable paths
- `.clawignore` expanded: `.env.*` wildcard, tests/, dev artifacts
- Input validation added for all user-supplied arguments (ratings, limits, storefronts)
- `JSONDecodeError` handler no longer leaks file content in error messages

### Fixed

- `disliked_artist_ids` renamed to `disliked_song_ids` (matched actual API data)
- Homepage URL pointed to correct GitHub user (`and3rn3t`)
- README strategy count corrected from 4 to 5

## [2.0.0] — 2026-02-23

### Added

- Taste profiler with 7 data sources (recently played, heavy rotation, library, ratings, recommendations, Replay)
- 5 playlist strategies: Deep Cuts, Mood/Activity, Trend Radar, Constellation Discovery, Playlist Refresh
- Apple Music API wrapper with 20+ commands
- Playlist builder with direct Apple Music library integration
- Developer token generator (PyJWT)
- Cron support for weekly auto-playlists
- Full reference docs: auth setup, API reference, playlist strategies

## [1.0.0] — 2026-02-22

### Added

- Initial skill scaffold
- Basic Apple Music API integration
- README and SKILL.md
