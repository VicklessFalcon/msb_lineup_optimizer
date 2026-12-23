# Mario Superstar Baseball lineup optimizer

Pick a mode (Superstars Off, Superstars On or Big Balla), a stadium and nine characters. It works out expected runs per game and finds the batting order that scores the most.

Use it: https://vicklessfalcon.github.io/msb_lineup_optimizer/

## How it works
- Built from Project Rio ranked and tournament games with complete logs, 2023 to December 2026: 1.7M plate appearances in Superstars Off, 151,000 in Superstars On and 148,000 in Big Balla.
- Each hitter has real rates for every base and out situation (strikeout, walk, out types, single to home run). Runners advance and steal the way real runners of the same speed did.
- **Chemistry:** the sim tracks which hitter is on each base. With a 90+ chemistry runner on, the hitter's rates shift by what really happened for that character.
- **Stadium:** each character's rates shift by park.
- **On-deck hitter (Superstars Off only):** walk rates for Bowser, DK, Petey and the Bros depend on who bats next.
- **Star sharing (Superstars Off only):** the team starts with the stars its captain usually brings, each hitter spends and earns them at his own rate, and his results depend on how many the team has.
- Runs are exact expected values, not random simulations, scaled to match real scoring.

## How far to trust it
Tested on real lineups the model was not built from. A slope of 1 means gains were the size it predicted.

| Part | Superstars Off | Superstars On | Big Balla |
|---|---|---|---|
| Batting order | 0.72 ± 0.15 | -0.30 ± 0.81 | 0.81 ± 0.67 |
| Chemistry | 0.60 ± 0.17 | -0.23 ± 1.15 | 1.98 ± 0.68 |
| On-deck walks | 0.93 ± 0.52 | not used | not used |
| Star sharing, order | 1.03 ± 0.56 | 0.75 ± 2.31, not used | no star swings |

Superstars Off order advice holds up, at about 70% of the size shown. Superstars On is unproven. The other rows were measured before star sharing was added; with it, the Superstars Off batting order slope is about 0.8. Lineup-spot effects were tested and left out: with the player held the same, they were too small to matter. Not modelled: who is pitching, and star sharing in Superstars On.

## Files
- `index.html`, `worker.js`, `sim.js`: the whole site (no build step). `sim.js` also runs in Node.
- `model_stars_off.json`, `model_stars_on.json`, `model_big_balla.json`: the rates for each mode.
- `analysis/`: the scripts behind the models, in run order: `pa.py`, `fit.py`, `prep_validation.py`, `validate.js`, `validate.py`, `finish.py`, `star_fit.py`, `validate_stars.js`, `validate_stars.py`, `finish_stars.py`. `slot_test.py`, `star_study.js`, `study.js`, `study_sum.py`, `deck_split.js` and `deck_study.js` are the follow-up studies. They need a cleaned copy of the Project Rio database, which is not in this repo.

After changing a model or `sim.js`, bump the `?v=` number in `index.html` so browsers load the new files.

Fan-made and free. Not affiliated with Nintendo or Project Rio.
