# Third-Party Notices

The Clawd portions of `hooks/register.tsx`, `hooks/sprites.ts`, `.claude-plugin/icon.png`, and the Clawd state definitions in `types/index.d.ts` are adapted from Revono's `clawd-pet` 1.0.6 (https://github.com/Revono/clawd-pet), licensed under the MIT License.

Modifications:
- Renamed plugin state key from `clawd-pet` to `quota-log`.
- Split the input bar so Clawd occupies the left side and live context weather + token usage occupy the right side.
- Combined Clawd and usage hooks into a single `register.tsx` to satisfy Claude Code's single-handler-per-event plugin constraint.
