# Models vs the sportsbook market: method and audit trail

Started Dec 13, 2026. It runs every morning, right after the day's games are graded.
Code: `models/market_track/track.py`. Outputs: `games.csv` has one row per model per game, and `summary.json` holds the aggregates that the dashboard shows.

## What is compared
- **Models.**
  - v8.8 F: team model, frozen coefficients, graded since Nov 30.
  - v8.9 F: v8.8 plus a smoothed goal rate. It is the main model, it drives the betting plan, and it has been graded since Dec 8.
  - v9.0 F: v8.9 plus lineup talent. It is a challenger, graded from Dec 13.
- **The model's number for each game.** This is the 9 AM ET locked forecast, the one that gets graded. Later goalie revisions are shown on the dashboard but are never scored here.
- **Market.** The average no-vig home-win probability at FanDuel and DraftKings, for the moneyline, which includes overtime and shootouts.
  - It comes from the last odds pull before puck drop. The pull runs daily at about 12:13 PM ET, so these are midday lines, not closing lines.
  - The vig is removed by normalising each book's two implied probabilities so they sum to 1.
- **Outcome.** The official NHL final, confirmed by two official sources: the api-web.nhle.com scoreboard and the home team's season feed.

## Metrics
| Metric | Meaning |
|---|---|
| Picks right | How often the side given more than a 50% chance won |
| Brier score | Mean of (p − outcome)². Lower is better; 0.25 is a coin flip |
| Brier gap | Model Brier minus market Brier. Negative means the model beat the market. The 95% CI comes from a bootstrap that resamples games (4,000 draws, fixed seed) |
| Log loss | Mean negative log-likelihood. Punishes confident misses |
| Games closer | Number of games where the model's probability was nearer the result than the market's |
| Disagreements | Games where the model and the market picked different favourites, and who was right |
| Paper bets | $1 flat on the side the model rates at least 3 points above the market, at the better FanDuel/DraftKings price. This is not the live betting plan, which uses a 50/50 blend and Kelly sizing |
| Calibration | Favourite's predicted chance against its actual win rate, in bins |

## Integrity guarantees
- Forecast logs and results logs are append-only. Past predictions and model coefficients are never edited.
- Every forecast carries a UTC lock timestamp. The tracker reports how many forecasts were locked before puck drop and how many before the odds were pulled.
  - Every scored forecast so far was locked before puck drop.
  - A few early v8.8 forecasts were locked after that day's odds pull. The models never read odds, so this cannot leak market information.
- The tracker checks that each graded probability matches the value in the timestamped lock file (`lock_matches_grade`).
- Games with no pre-game odds pull are left out rather than filled in. Dec 12 is one such day: there was no pull before the games started.
- Raw inputs are kept in the project:
  - Daily Faceoff goalie pages, saved as HTML with read times.
  - MoneyPuck downloads, in `moneypuck_2026-27/<date>_direct/`.
  - Odds pulls, in `odds/v1/output/`.

## Reading the numbers honestly
- Betting markets are a strong benchmark. Matching them is already a good result, and beating them over a large sample is rare.
- A few dozen games cannot separate the model from the market. Treat any gap whose 95% interval includes zero as noise.
- As of Dec 13:
  - v8.8 is level with the market over 73 games: the Brier gap is +0.0001, with a CI from −0.011 to +0.011.
  - v8.9 trails the market over its first 28 games: the gap is +0.017, with a CI from +0.002 to +0.032. That is worth watching as more games come in.

## Dec 16: bet-plan goalie rule tracked
- After the month-one review, Jamis chose to have bet plans use the starting-goalie term only when Daily Faceoff lists both starters as Confirmed.
- The tracker scores this as "v8.9 goalie-if-confirmed (bet plans)". It is built from the same 9 AM locked v8.9 files: F89_no_starter_home, or F89_home when both starters were Confirmed. The graded v8.9 logs are not changed.
- On Dec 8-15 (48 games) it scored a Brier of 0.2275, against 0.2340 for v8.9 and 0.2253 for the market. This result was seen before the rule was chosen, so only games from Dec 17 on are a clean test.
