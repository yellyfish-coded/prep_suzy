# Colors and type

## Key files
- `frontend/app/globals.css`: every color and font token
- `frontend/app/layout.tsx`: loads the fonts

## Colors
Use the token as a class, such as `bg-ink` or `text-muted`.

| Token | Value | Use |
|---|---|---|
| `ink` | #0E0F13 | Text, primary buttons, page headers |
| `muted` | #5A5E6A | Secondary text |
| `line` | #E1E3E9 | Card borders, dividers |
| `edge` | #C9CCD6 | Field and button borders |
| `soft` | #C8CBD6 | Secondary text on `ink` |
| `rule` | #2C2E37 | Dividers on `ink` |
| `tint` | #EEF1FF | Light panels |
| `brand` | #3D55F5 | Brand blue |
| `link` | #2F45E0 | Links |
| `sky` | #7E93FF | Technical topics |
| `tangerine` | #FF9B54 | HR topics, logo, step progress |
| `mint` | #3ED6BE | Project topics |
| `good` | #0A5A51 | Success text |
| `bad` | #A32222 | Error text, delete buttons |

## Type
- Body: Figtree, 17px (`font-sans`, the default)
- Headings: Gabarito, bold (`font-display`)
- Page title: 38px on phones, 56px on wider screens, set by `PageHeader`
- Section title: 26px, `sectionTitle` in `frontend/components/ui.ts`
- Field label: 15px, `label` in `frontend/components/ui.ts`

## Spacing
- Tailwind scale. Page width (1160px) and side padding come from `wrap` in `ui.ts`.
- The main breakpoint is `sm`. Design for a phone first.

## Rules and gotchas
- Light mode only. No drop shadows.
- Some status and message colors are written as hex in `StatusBadge.tsx` and `States.tsx`. Reuse those components instead of copying the values.
- Never show a status by color alone. Keep the focus outline.
- There is no `tailwind.config` file. Tokens are in the `@theme` block.

## Last updated
2027-01-01, when the docs were first written.
