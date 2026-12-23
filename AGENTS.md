# auto-dev-plugin

The Auto.dev plugin for Claude and for ChatGPT, built from one source. The Claude directory reads the `release` branch, which CI fills with the build output on each push to `main`. The ChatGPT plugin is a ZIP.

## Edit `src/`, never the build output

Build output, committed because CI copies it to `release` as it is: `skills/`, `.claude-plugin/`, `.mcp.json`, `LICENSE`, root `README.md`.
A hand edit there is overwritten by the next build, and CI fails a pull request whose output doesn't match `src/`.

| To change | Edit |
| --- | --- |
| A skill | `src/skills/<name>/SKILL.md` |
| Text several skills share | `src/shared/*.md` |
| A script (`market.py`, `loan.py`, `vins.py`) | `src/shared/`, and add the case to `evals/test_scripts.py` |
| A price or plan price | `prices.json` |
| Claude manifest, README, icon | `src/claude/` |
| ChatGPT manifest, review test cases, icons | `src/chatgpt/` |

Then run `node build.mjs` and commit `src/` and the output together.

## Build

- `node build.mjs`: Claude plugin into the repo root, ChatGPT plugin into `dist/chatgpt-plugin` (git-ignored).
- `node build.mjs --zip`: also `dist/auto-dev-openai-plugin.zip`, the file to upload to OpenAI.
- `node build.mjs --live`: also checks `prices.json` against auto.dev/pricing.

## Rules the build enforces

- ChatGPT skills never mention a price, a plan or a trial; OpenAI refuses them. Wrap such text in `{{claude}}…{{end}}`.
- A skill names only tools in the `TOOLS` list in `build.mjs`. Add a tool there when the MCP server (`auto-dot-dev/mcp`) gains one.
- The repo is public, and the build output reaches Claude users. No secrets, no reviewer sign-in details.
- Never push to `release` by hand. The directory refuses a tree that holds `src/`, `evals/`, `build.mjs`, `AGENTS.md` or `CLAUDE.md`, so those stay on `main`.

## Release

- Claude: raise `version` in `src/claude/.claude-plugin/plugin.json`, build, `claude plugin validate .`, merge to `main`. CI then updates `release`.
- ChatGPT: raise `version` in `src/chatgpt/plugin.json`, keep `name` as it is, `node build.mjs --zip`, upload the ZIP.

More in `src/README.md`.
