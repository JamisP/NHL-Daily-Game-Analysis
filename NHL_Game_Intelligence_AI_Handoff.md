# NHL Game Intelligence — AI project handoff

**Export date:** 2026-11-30 · **Latest available snapshot:** 2026-11-30 13:58:36 ET · **Dashboard:** v8.6 · **Timezone:** America/New_York

## Start here (instructions for the receiving AI)

Continue this NHL-only analytics project from the supplied evidence, not from invented data or an assumption that historical information is current. Read this document and `00_start_here/NHL_Game_Intelligence_Master_Prompt.md`, then inspect `manifest.json`, the latest CSVs and `01_latest/derived/dashboard_data_v8_5.json`. The master prompt is the original operating specification; this handoff supersedes it where the project has since evolved. Preserve the original data and historical forecasts. Treat all dates, roster assignments, confirmations, scores, links and market quotes as snapshot claims to verify before using them prospectively. Use the real current date in Eastern time; never reuse November 25 or 30 as today's date. No credential is included. No subscription, installed automation, shared database or current live access is transferred.

**Immediate next task:** merge the v8.4 local update workflow with the v8.6 interface while retaining the new model A–D and player E outputs. Obtain missing raw game records from Nov 25 onward, verify official NHL results and roster IDs, and reconstruct a reproducible version of the latest model before claiming an automated retraining system. Do not replace the clickable Game Center with a table-only home page. Keep prior forecasts and experimental results intact. If the receiving AI cannot execute code or access a network, explicitly state that limitation; request updated data or supply a local procedure instead.

## 1. Objectives and user preferences

- Independent in-house NHL win and player forecasts, using MoneyPuck as an input rather than relying on its published predictions. Eventually develop our own shot-level expected-goals model if adequate play-by-play features and training/validation data are available.
- One compact Daily Slate with team logos, team-color gradients, time/status, top three favorites and competitive underdogs (model probability 40–48%), expandable odds comparisons where data exists, and selectable game cards. Clicking a matchup must reveal its data on the same page; research and challenger comparisons belong elsewhere.
- Detailed per-game Overview, Goalies, Players & Props, Lineups & Lines, Travel & Rest, News and Sources. Desired fuller scope: 5v5/team strength, special teams, faceoffs, zone starts, actual line-vs-pair overlap, individual usage, injury availability, and official postgame evidence. Provide matchup-specific news and source links with publication time, summary, and material/potential/context/speculative relevance. Numerical adjustments need validation; don't assign arbitrary news bonuses.
- Other tabs: Player Intelligence, History, Model Lab, Model Performance, Data Center. Retain historical prediction versions, prior results, training and calibration metrics. Export CSVs.
- One-click Update Dashboard, no fresh prompt required when running the app; ultimately refresh all sources, retrain only where appropriate, lock forecasts, audit results and retain last good snapshot if requests fail. A local or hosted backend is needed for secure keys and reliable automatic updates; static HTML alone does not provide it. User previously preferred keeping this within ChatGPT rather than Lovable; local launchers are an interim implementation. No live hosted shared website is established by the files.
- FanDuel and DraftKings only for current odds integration; only NHL (`icehockey_nhl`), no other sport searches or requests. Conserve request credits and avoid unnecessary large context ingestion. User wants morning update and late-afternoon goalie refresh; earlier report scheduling is a conversation claim, not an exported running job.

## 2. Source inventory and coverage

All paths below are relative to the export ZIP. Original file names retained, so original engine code can use them. Data are supplied snapshots, not independently re-fetched for this export.

| Source | Path | Coverage |
|---|---|---|
| MoneyPuck season skaters | `02_raw_moneypuck/skaters.csv` | 3,945 situation rows; 789 players |
| MoneyPuck season goalies | `02_raw_moneypuck/goalies.csv` | 395 situation rows; 79 goalies |
| MoneyPuck season teams | `02_raw_moneypuck/teams.csv` | 160 situation rows; 32 teams |
| MoneyPuck season lines | `02_raw_moneypuck/lines.csv` | 1,244 combinations |
| Skater game logs | `02_raw_moneypuck/2026.zip` | 69,295 rows, 385 distinct games |
| Goalie game logs | `02_raw_moneypuck/2026 (1).zip` | 4,060 rows, 385 distinct games |
| Line game logs | `02_raw_moneypuck/2026 (2).zip` | 24,713 rows, 385 distinct games |
| Latest forecasts | `01_latest/forecasts.csv` | 5 upcoming games as of snapshot |
| Latest player board | `01_latest/player_board.csv` | 182 candidates |
| Latest historical holdout | `01_latest/backtest_holdout.csv` | 112 games with winner labels and A–D probabilities |
| Latest source dashboard | `01_latest/NHL_Game_Intelligence_v8_5_Dashboard.html` | embedded schedule, projections, scores, coefficients, archive summary |
| Latest UI | `01_latest/NHL_Game_Intelligence_Dashboard_v8_6.html` | restored game cards/detail panels; same model calculations |
| Parsed latest data | `01_latest/derived/dashboard_data_v8_5.json` | machine-readable extraction of embedded source data |

**Important gap:** Each raw game-log ZIP contains a single member named `2026.csv`; extract separately, never overwrite. Raw game dates are 2026-09-29 to 2026-11-24. The season aggregate files were supplied with that older snapshot and have no explicit retrieval/cutoff stamp. The latest v8.5 data *reports* 429 games through Nov 29; the 44 additional raw games and complete v8.5 training code/scaler are not present in this export. Do not assume v8.5 can be reproduced exactly with the v0.2 code or that the entire 429-game history is available at row level. Recover missing logs and metadata before training. The current History UI contains the 112-game holdout, not every game's verified final score. Game logs with tied skater-recorded goals do not identify shootout winners; resolve via official finals. A 30-game unknown-winner count is reported by v8.5. Validate with official NHL schedule/IDs before treating raw records as ground truth. Other project conversations are represented only through available files and summarized project requirements, not complete chat transcripts.

## 3. Model versions and evidence

### Latest v8.5/v8.6 definitions (source: uploaded v8.5 HTML, latest CSVs)

All team probability columns A/B/C/D/scenario are HOME win probabilities; away is 1−home. `am/hm` are goals-based means; `xam/xhm` are reconstructed expected-goals means. The dashboard describes:

- **A Original Poisson:** five-game prior of three goals, independent Poisson, tied regulation distribution split equally.
- **B Expected goals:** reconstructed individual xG totals, 70% season / 30% last ten with shrinkage. Largest reported season aggregate difference 0.819 xG across 32 teams.
- **C Team goalie-adjusted:** B with shrunk team GSAx/60 (70% season / 30% last five). Separate named-starter scenario substitutes confirmed starters with prior stats only, not backtested.
- **D Fitted challenger:** regularized logistic fit on A/B log odds, team goalie differential, back-to-back differential and special-teams xG differential. Intercept represents average home effect. Embedded coefficient vector and intercept are in the extracted JSON. Exact training implementation, feature transforms and scaler are not included in v8.5; do not assume the coefficient vector alone suffices for inference.
- **E Player model:** season situation-specific rates, minutes projected 50% season average / 50% last five. 5v5 and 5v4 only, not full-game probabilities; conditional on participation. For situation s, lambda = sum(ixG/60_s × projected minutes_s/60); P(goal≥1) = 1−exp(−lambda) under Poisson. Expected shots uses separate shot rate; P(3+ shots) from Poisson count distribution. CSV has evrate/pprate (ixG per 60), evhist/pphist (historical average minutes), evproj/ppproj (projected minutes), evshotsrate/ppshotsrate, n, goal, xg, shots, over25. No verified actual lineup or full-game prop comparison.

### Current team holdout (recomputed from supplied 112 rows)

| Model | Correct | Accuracy | Brier | Log loss |
|---|---:|---:|---:|---:|
| A | 58 | 51.8% | .247543 | .688223 |
| B | 65 | 58.0% | .242290 | .677667 |
| C | 59 | 52.7% | .246767 | .686765 |
| D | 60 | 53.6% | .256061 | .711482 |

207 earlier eligible training games; chronological test begins 2026-11-13; 80 warmup and 30 unknown-winner games excluded from target labels. Player holdout reported in dashboard: 4,121 actual-participation observations, goal Brier .112347, shot MAE .977622. The latest holdout is retrospective, not independent prospective validation; no formal production promotion. Model B is default UI display, not a proven superior production model. C and confirmed-starter scenario are distinct. Do not merge these metrics with old versions or compare changing samples as if identical.

### Earlier models and archives

- v5: season rates integrated; v6: 385 game logs; v6 player walk-forward test 10,077 appearances across 310 games, season-only vs 35% season/40% last 5/25% last 10 TOI. TOI MAE 1.819 vs 1.797 min, shots MAE .996 vs .997, goal Brier .11443 vs .11443, log loss .38066 vs .38061. Weighting had small TOI benefit only. Historical file in `03_forecasts_and_audits/`.
- v7 engine v0.1: six-feature standardized regularized logistic regression (C=.15), 5v5 xG differential, special teams xG differential, historical team GSAx, goal differential, recent xG differential, rest. Dates strictly before forecast day. Baseline smoothed goals-only Poisson. 185 training / 90 test / 275 eligible: baseline 58.9%/.2429/.6787 vs challenger 48.9%/.2775/.7571 (accuracy/Brier/log loss).
- v8 engine v0.2 adds lineup ixG and on-ice differential proxies from previous-game roster, venue-to-venue distance, time-zone crossings, and seven-day schedule congestion. 250 aggregate 5v5 minutes assumption; shrink rates to .65 ixG/60 and zero on-ice differential with 120-minute prior (see code). Actual travel and lineups unverified. On reused 90-game holdout 46.7%/.2815/.7686. News metadata is static, not a numeric model input. Both engine ZIPs contain runnable source, requirements, outputs, coefficients and scaler; v0.2 has context/news JSON.
- v8.3 goalie adjustment: relative starter vs team GSAx/60, season/recent performance, 600-minute shrinkage prior and half adjustment to opponent goal mean; provisional not optimized. Apply only named confirmed starter; separate likely scenario. Historical snapshot archived.
- v8.4 audit Nov 25 (14 games × 4 models): primary 7/14, .250506 Brier/.694229 loss; v0.1 8/14, .244964/.682339; v0.2 6/14, .272260/.740073; goalie revision 7/14, .255829/.704904. Audit CSV includes scores and outcome labels; independently verify if used as authoritative results. One slate is insufficient to promote models. v8.4 local updater covers NHL schedule/finals, simple scoring-rate forecasts and audit only. v8.6 is a static layout revision, not a functioning merged updater.

## 4. Latest snapshot (not a live recommendation)

| Away @ Home | ET | A home | B home | C home | D home | Starter scenario home |
|---|---|---:|---:|---:|---:|---:|
| CAR @ NYR | 19:00 | 37.7% | 44.6% | 42.6% | 41.8% | 43.8% |
| CBJ @ PIT | 19:00 | 51.6% | 50.3% | 46.2% | 59.1% | 46.5% |
| PHI @ TOR | 19:30 | 53.4% | 47.5% | 51.4% | 46.7% | 51.3% |
| CHI @ WPG | 19:30 | 56.1% | 55.4% | 56.0% | 82.1% | — |
| MTL @ UTA | 21:30 | 51.0% | 54.7% | 47.1% | 71.6% | 42.5% |

OTT @ NSH (13:00 ET) had already passed scheduled start at snapshot; no new forecast. All five forecasts are explicitly prospective **unlocked snapshots**, not production locks. No new live odds in the supplied latest data.

### Goalie reports embedded in the snapshot (verify before use)

| Matchup | Away goalie/status | Home goalie/status |
|---|---|---|
| OTT @ NSH | Linus Ullmark — Confirmed | Juuse Saros — Confirmed |
| CAR @ NYR | Brandon Bussi — Likely | Joonas Korpisalo — Confirmed |
| CBJ @ PIT | Cam Talbot — Confirmed | Sergei Murashov — Confirmed |
| PHI @ TOR | Dan Vladar — Confirmed | Anthony Stolarz — Likely |
| CHI @ WPG | Drew Commesso — Unconfirmed | Stuart Skinner — Likely |
| MTL @ UTA | Jacob Fowler — Confirmed | Karel Vejmelka — Likely |

## 5. Data feeds and operational plan

- MoneyPuck downloads: https://moneypuck.com/data.htm — published CSV/ZIP downloads, not a documented public REST API. Attribute MoneyPuck, respect usage terms and obtain necessary permission for commercial use. Downloader utility in v0.1/v0.2 takes published URLs, validates downloads and retains existing file on failure. Live network success not verified. Do not scrape unpublished endpoints without permission. Obtain team game logs, shot data and additional historical seasons for validation; avoid downloading unnecessary files.
- Official NHL: https://www.nhl.com/; public-facing score/schedule endpoints used in `start.py` and `audit_nhl.py` are not guaranteed supported APIs. Use official game IDs, results including OT/SO, official boxscores and shift charts; verify current availability, roster/team IDs, and source timestamps. Latest snapshot's schedule source is https://www.nhl.com/news/nhl-on-tap-news-and-notes-november-30-2026.
- Starting goalies: https://www.dailyfaceoff.com/starting-goalies/2026-11-30 (change date), then official team/beat confirmation. Distinguish confirmed/likely/unconfirmed. Preserve retrieval and publication timestamps; use team prior if unknown. Treat supplied goalie and team pairings as historical source claims, not current truths.
- Odds: https://the-odds-api.com/ and https://the-odds-api.com/sports/nhl-odds.html. The connector uses `/v4/sports/icehockey_nhl/odds` for `h2h`, then per-event `/events/{id}/odds` only for `player_goal_scorer_anytime,player_shots_on_goal` when props enabled. `bookmakers=fanduel,draftkings`, American prices, selected ET day upcoming games, estimated cap and returned quota headers. Add other NHL markets only if requested/necessary (verify keys/coverage). No live key or verified current odds in export; prior attempted network connection failed. Earlier dashboards may contain historical third-party market snapshots, not live feed data. Never expose API secrets in HTML, ZIP, logs or prompts; rotate previously disclosed key and set `ODDS_API_KEY` securely. User preference is low token and credit consumption, no other sports. Match event ID/player ID/market/line/side/timestamp; retain raw prices and no-vig only for complete mutually exclusive two-way markets. American +a implied 100/(100+a), −a implied a/(100+a) with a positive magnitude. Raw break-even probability differs from no-vig; no assumed profitable wagers.
- News: official NHL/team sites first, credible dated beat reporting second. Capture source links, publication/retrieval times and classification. v0.2 news.json is Nov 25 snapshot; no current matchup news supplied for Nov 30. Do not backfill with articles published after forecast cutoff.

**Daily sequence:** confirm local date and schedule; fetch finalized results since last update; audit old locked forecasts; fetch and validate incremental MoneyPuck/official data; build prior-only features; calculate models and roster-conditioned scenarios; publish clean Daily Slate; refresh before puck drop (morning, late afternoon, ~30 minutes before each game as feasible); save immutable versions with UTC time, source cutoff and uncertainty; evaluate after final; refit in separate version with added data. Proposed times are not installed jobs. Never use already-started games as prospective forecasts. Do not mix today’s games into training before scoring their frozen predictions.

**Data integrity:** append-only forecast and result tables; join by official game ID/date with version and UTC forecast time; maintain provenance for each source/metric; do not sum `all` with situation breakdowns; game-log `icetime` is in seconds, convert to minutes before applying per-60 rates. Avoid leakage from season summaries in historical tests. Check identities, duplicates, freshness, missingness, date coverage, team/opponent consistency, and totals. Evaluate accuracy, Brier=(p−y)^2, log loss, calibration, goal/shot MAE and stratified uncertainty. Keep retrospective and locked prospective metrics separate. Never overwrite forecasts after the result. Train on older seasons, validate forward in time, maintain untouched test dates; test feature ablations and calibration rather than changing weights from a single slate.

## 6. Implementation files and next steps

- `04_engine/` includes the original v0.1/v0.2 ZIPs and extracted versions, including Python source (`team_model.py`, `context_features.py`, `download_moneypuck.py`, `odds_nhl.py`, `audit_nhl.py`), dependencies and output files. Read each README. Their model method differs from latest v8.5 A–D. Use new output directories for training runs. Example: extract v0.2, install requirements, run `python team_model.py --data /path/to/02_raw_moneypuck --out output/new_run --date YYYY-MM-DD --slate /path/to/verified_slate.json` (slate objects: time_et, away, home). No exact v8.5 rebuild script present.
- `05_local_updater/` includes original v8.4 package and extracted `start.py`, seed/history data, dashboard and Windows/Mac launchers. Python 3.10+; network access required for live scores. Back up `state.json`; prior README notes >31-day gap needs backfill. The older engine isn't automatically connected to v8.6. Use latest HTML as interface target, not the v8.4 frontend as a replacement.
- `06_dashboard_archive/` retains earlier HTML and browser packages, including richer historical line/goalie/player/news context; treat each as dated archive only. `01_latest/` has source v8.5 and revised v8.6 (HTML and browser-ready ZIP). Extract ZIP and open HTML in real browser; attachment previews may show source code. External logos need internet.
- `03_forecasts_and_audits/` retains November 25 versioned forecasts, audit, player backtest and tracker workbook; `01_latest/backtest_holdout.csv` is the newer holdout, not a locked prediction log.

**Priorities:** (1) acquire missing game-level data and official shootout outcomes; (2) make latest A–E reproducible, validate and freeze a model registry; (3) integrate one-click updater with latest game cards and durable storage; (4) verify starters, injuries, current roster/PP deployment, news and schedule context; (5) test NHL-only odds connector with a rotated key in permitted environment and import timestamped prices; (6) historical seasons, ablation/calibration and matchup-adjusted player model; (7) develop independent shot-level xG only after acquiring adequate training data. Maintain explicit missing-data states and no automatic production promotion.

## 7. Copy/paste starter message for another AI

> You are continuing my NHL Game Intelligence project. Read this handoff, original master prompt and the manifest, then inspect the latest JSON/CSVs and v8.6 HTML. Preserve the streamlined Daily Slate with clickable per-game cards and detailed matchup tabs; keep model research in Model Lab. Only use NHL data and FanDuel/DraftKings if odds are requested. Keep all secrets out of files. Check the current ET date, official schedule and source freshness, identify missing raw files and don't fabricate inputs. Preserve every prior forecast and version; distinguish retrospective validation from prospective locks. Build a reproducible model and one-click updater by merging the older local engine with the latest UI, without changing model probabilities unless data and validation justify it. Begin by reporting what you can actually access, the current data cutoffs, and the next concrete implementation step.

