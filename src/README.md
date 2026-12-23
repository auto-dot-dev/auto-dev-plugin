# Auto.dev skills: one source, two plugins

Nine skills written once in `src/skills`, built into a Claude plugin and a ChatGPT plugin. Four follow the job, five follow the role. Only
the one a request needs is loaded. Another, for developers who write code against the API, is its own repo, `drivly/auto-dev-skill`.
It installs on its own, so people asking about cars never load API docs.

The Claude directory reads the `release` branch, which CI fills from `main` with the build output alone. So `skills/`, `.claude-plugin/`, `.mcp.json`, `LICENSE` and the root `README.md` are build
output: edit `src/` and rebuild, never those. CI fails a pull request whose committed output doesn't match a fresh build.

| Skill | Job |
| --- | --- |
| `find-cars` | Search listings and rank a shortlist |
| `deal-check` | Judge, negotiate or set the price of one used car |
| `vehicle-data` | Facts on one VIN, plate or dealer |
| `vehicle-lists` | Clean a list of VINs and add data to every row |
| `dealer-desk` | Dealers, groups, auction and wholesale: appraise, bid, price the lot, aging, stock, descriptions, desking |
| `lender-desk` | Lenders: collateral, loan to value, deal paperwork, loan book, repossessions |
| `insurance-desk` | Adjusters and appraisers: comparable cars, replacement cost, offers, policy book |
| `fleet-desk` | Fleets: recall sweep, resale, replace or keep, matching units |
| `market-report` | Analysts, automakers, investors: supply, asking prices, regions, dealers, changes |

## Build

```sh
node build.mjs          # Claude plugin into the repo root, ChatGPT plugin into dist/chatgpt-plugin
node build.mjs --zip    # also writes dist/auto-dev-openai-plugin.zip, the file to upload to OpenAI
node build.mjs --live   # also checks prices.json against auto.dev/pricing
```

The build fails if a script test fails, a tool name is wrong, a file is missing, a description is too long, or the ChatGPT
version mentions a plan or a price.

- **A price changed?** Edit `prices.json`. Nothing else holds a number except one range in `vehicle-data`.
- **Shared text** in `src/shared`: `{{limits}}` (plan limits and upgrades), `{{market}}` (pull and compare like cars), `{{batch}}` (run a list).
- **Text for one app only?** Wrap it in `{{claude}}…{{end}}` or `{{chatgpt}}…{{end}}`.
- **The price rules** live in `src/shared/market.py`, and `evals/test_scripts.py` holds every case that once broke them.
- **Evals:** `evals/triggers.json` (which skill should load) and `evals/tasks.json` (what a good answer must hold).

## Before uploading

- **Claude:** `claude plugin validate .`, raise `version` in `src/claude/.claude-plugin/plugin.json`, commit the build.
- **ChatGPT:** the plugin `name` must stay as it is, raise `version` in `src/chatgpt/plugin.json`, add `review.demo_recording_url`, and never put reviewer
  sign-in details in the ZIP.
