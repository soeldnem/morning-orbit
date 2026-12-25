# Morning Orbit

A daily news briefing of about six minutes: what moved the world's stock markets, a look at Europe's and Germany's economy, news from space, and four different sciences. Researched, written and voiced by AI.

| Path | What it does |
| --- | --- |
| `docs/` | The public podcast feed (`feed.xml`), cover and the last 14 episodes. Only this folder is served to podcast apps, the repo stays private |
| `page/index.html` | The listener's page: player, votes, notes, rules. Votes and rules are stored privately, not here |
| `tools/news.py`, `tools/feeds.txt` | Free sources read straight from the publisher: agencies, journals, statistics offices, fund value, ECB rate, study dates. Skips sites that turn AI tools away |
| `tools/setup.sh` | Installs the voice engine (Kokoro-82M, Apache 2.0) and downloads the model |
| `tools/learn.py` | Turns votes and rules into the next running order |
| `tools/check.py` | Editorial gate: sources, numbers, repeats, length, banned words |
| `tools/render.py` | Voice, chapters, and a check that the speech matches the script |
| `tools/publish.py` | Updates the feed and the files for the listener's page |
| `tools/guard.py`, `tools/push.sh` | Privacy gate before every push: private words, addresses, keys, time zones, hidden file details |
| `functions/` | Lets podcast apps load parts of an episode |
| `tools/site.txt` | Address of the feed |
| `tests/` | `python3 -m pytest -q tests` |
