# NHL sportsbook odds connector v1 (created 2026-11-30)

Pulls NHL odds for FanDuel, DraftKings and 8 other US books through **The Odds API** (the-odds-api.com, v4).
FanDuel and DraftKings do not offer public data APIs, so this uses a licensed odds aggregator rather than
scraping the sportsbook sites. Python 3.9+ standard library only (no installs).

## Books
Default (10 books = 1 credit per market): `fanduel, draftkings, betmgm, betrivers, espnbet (theScore Bet),
hardrockbet, ballybet, bovada, betonlineag, lowvig`.
Paid-plan only on The Odds API: `williamhill_us` (Caesars), `fanatics`, `circasports`. Add them with `--books` if your
plan includes them. Going past 10 books doubles the credit cost of every request.

## Run
```
export ODDS_API_KEY=your_new_key      # Windows: set ODDS_API_KEY=your_new_key   (or leave unset: hidden prompt)
python odds_nhl.py --dry-run --props  # plan + credit estimate, sends nothing
python odds_nhl.py                    # moneyline, today's ET slate, about 1 credit
python odds_nhl.py --game-markets h2h,spreads   # + puck line (±1.5), 1 more credit per run
python odds_nhl.py --props            # + anytime goal and shots on goal, about 2 credits per game
python odds_nhl.py --forecast ../../models/v8_8/forecast_log_v8_8.csv   # adds model vs market file
```
`--max-credits` (default 25) is a hard cap per run. The game list comes from the free `/events` endpoint first, so an
empty slate costs nothing.

## Outputs (new timestamped files in `output/`, never overwritten)
- `nhl_odds_raw_*.csv`: every price as returned, American format, with the book's `last_update` and our retrieval time.
- `nhl_odds_novig_*.csv`: no-vig probabilities, only for complete two-way markets from one book (moneyline home/away, puck line home/away at opposite ±1.5,
  shots on goal Over/Under at the same line). Anytime goal is one-sided, so it is never de-vigged.
- `nhl_model_vs_market_*.csv` (with `--forecast`): Model F home-win number next to each book's no-vig home number.
  This is a side-by-side record for calibration study only. It is not a betting signal and makes no recommendations.

## Safety
The key is read from `ODDS_API_KEY` or a hidden prompt, and is never written to files, output or error messages.
Only `icehockey_nhl` is requested. Forecast logs are read only. Rotate the key that was shared in chat earlier.

Tested offline with a sample response (incomplete markets correctly skipped). Not yet tested against the live API.
