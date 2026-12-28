# Notes for AI agents

- Public repo: never commit private code, tokens, or `node_modules` / `public/` copied from private packages.
- Keep Kaun Hoon Main compatible with published posts and their quiz answers. Regenerate parity fixtures only from pinned Winplaybox/Remotion.
- Workflows that use secrets run only on `schedule` or `workflow_dispatch`.
- This migration only renders in dry mode; never upload to YouTube or socials.
- Never push to `main`; open a PR.
- Checks: `npm ci && npm run private && npm run check && ./scripts/golden.sh`.
