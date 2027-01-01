# Components

## Shared classes
In `frontend/components/ui.ts`:

| Name | Use |
|---|---|
| `wrap` | Page width and side padding |
| `primaryButton`, `secondaryButton`, `dangerButton`, `linkButton` | Every button |
| `card` | White card: 22px corners, 2px border, 7px bottom edge |
| `field`, `label` | Inputs, selects, text areas and their labels |
| `sectionTitle` | Heading inside a page |
| `chip(selected)` | Round choices that can be on or off |

## Shared components
In `frontend/components/`:

| File | Use |
|---|---|
| `PageHeader.tsx` | Dark header on every page. `size="compact"` for steps |
| `States.tsx` | `Loading`, `ErrorBox`, `Notice`, `Warning`, `Empty` |
| `StatusBadge.tsx` | Resume status |
| `FieldList.tsx` | Editable list of cards |
| `Bubble.tsx` | `Bubble`, `Logo`, `TopicBadge` |
| `Nav.tsx` | Top navigation |
| `ComingSoon.tsx` | Placeholder for screens that are not built |

## Rules and gotchas
- Every screen needs loading, empty and error states, using `States.tsx`.
- In `FieldList`, `multiline: true` gives a text area and `options: [...]` gives a dropdown with "Others" added. Values are always text.
- Use `aria-pressed` on chips and choice buttons, and a real `label` for every field.
- Corners: full for buttons, chips and badges; 22px for cards; `rounded-xl` for fields; `rounded-2xl` for messages.

## Last updated
2027-01-01, after adding dropdowns to `FieldList`.
