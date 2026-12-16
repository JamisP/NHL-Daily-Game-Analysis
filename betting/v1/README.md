# Moneyline underdog screen v1 (2026-12-06)

Analysis and record-keeping, not betting advice. Model F has not beaten the market yet (first-week review).

1. Pull fresh odds close to when you'd bet: `python odds_nhl.py` (in odds/v1).
2. Screen: `python dog_screen.py --bankroll 1000 --books fanduel,draftkings` (use only books you can legally use).
   Our estimate = 50% F (home correction now off by default; use --home-bias 0.027 for stale stats) + 50% market no-vig consensus. Flags underdogs with
   edge >= 3% at the best listed price. Stake = quarter Kelly, max 1% of bankroll per bet, 3% per day.
   Writes slips/screen_*.csv and appends candidates to bet_log.csv.
3. If you place a bet, fill placed_book / placed_american / placed_stake and set status to `placed`.
4. After games: `python grade_bets.py` fills result, profit and the closing price (last pull before start).
   CLV (beating the closing price) is the early signal; win/loss needs hundreds of bets to mean anything.
Flags: --model-weight, --home-bias, --min-edge, --kelly, --max-bet, --max-day, --include-favorites, --date, --odds.
