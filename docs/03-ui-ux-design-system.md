# 03 UI, UX and design system

## Design brief

Subject: a workspace for people who turn supplier spreadsheets for appliance parts into catalog listings.
Audience: catalog managers and listing writers who value accuracy over flair, and recruiters who will spend 60 to 90 seconds on the live demo.
Primary job: review generated copy quickly and trust it, because every number is traced to its source.

The visual world is the appliance service manual: stainless and enamel surfaces, control-panel navy, wiring diagrams, and the green and yellow earth-wire stripe that marks a safe ground. The product is literally about being grounded, so the earth-wire stripe is the one memorable element. Everything else stays quiet.

## UX strategy

1. Evidence over assurance. Do not say "AI verified". Show the nine numbers, where each came from, and the one that was not found.
2. Zero-friction first value. One button on the landing page loads a sample catalog and drops the visitor into the review workspace.
3. Review is the home screen. Importing and exporting serve the review loop.
4. Keyboard first, mouse friendly. Reviewing 25 items should be possible without touching the mouse.
5. Honest constraints. Quota, cold starts and scope limits are visible, explained and never shown as raw errors.
6. Progressive disclosure. Verdict and draft first; metrics and source details one step away.
7. Reversible actions. Approve, reject and edit can be undone for 10 seconds.

## Information architecture

Top-level navigation (left rail on desktop, bottom bar on mobile):

- Imports: list, new import, sample catalog
- Review: the queue and workspace (default after import)
- Export: summary, gating, downloads
- Insights: catalog health, ROI calculator
- Model: model card, eval explorer, failure analysis, serving fidelity
- Playground: single product with streaming-style result
- Settings: API keys, theme, bring your own endpoint, data deletion

Utility: quota meter in the header, theme toggle, status link in the footer.

## Core flows

### Flow A: first visit (recruiter path)
Landing -> "Try the sample catalog" -> guest created -> review workspace with 25 items, first item selected -> hover a number to see its source -> press A to approve -> Export button shows "Export 20 verified" -> download CSV.
Landing hero shows a real example: one source record on the left, the draft on the right, with trace underlines. No stock imagery and no gradient hero.

### Flow B: real import
Imports -> upload CSV -> mapping screen with auto-detected columns and a live preview of the first three normalized products -> readiness summary (ready, warnings, needs input) with fix hints -> "Generate 42 ready items" -> progress with the stripe sweeping across processed rows -> review.

### Flow C: reviewing
Select item -> read draft -> hover or focus numbers -> approve, edit, regenerate or reject. Blocked items show the unsupported number in red with a button "Fix and re-verify". Override asks for a reason.

### Flow D: export
Export screen lists counts by verdict and action, explains what is excluded, offers templates, and downloads. A second tab downloads the JSONL feedback file.

## Screen wireframes

Review workspace (desktop):

```
+------------------------------------------------------------------------------------+
| Groundwork   Imports  Review  Export  Insights  Model  Playground      Live runs 31 |
+---------------+----------------------------------------+---------------------------+
| Queue   25    | Source                                 | Draft                     |
| filter: all   |  Title    GE WE11M23 Heating Element   |  GE WE11M23 Heating       |
|               |  Brand    GE                           |  Element Assembly for     |
| ||| WE11M23   |  Part no. WE11M23                      |  Electric Dryers. ...     |
|     verified  |  Specs    dimensions: 1.5 x 2.5 x 3.5  |  numbers underlined       |
| ||| 37-2201   |  Features 1 Replacement dryer heating  |                           |
|     review    |           2 Includes the element and   |  Checks                   |
| |   B08NXQ    |                                        |   Numbers   9 of 9 found  |
|     blocked   |                                        |   Words     0.97          |
|               |                                        |   Length    52 words      |
|               |                                        |  [Approve] [Edit] [Regenerate] |
+---------------+----------------------------------------+---------------------------+
| J K move   A approve   E edit   X reject   R regenerate   G source highlight       |
+------------------------------------------------------------------------------------+
```

"|||" is the ground stripe edge on verified rows. Review rows carry a yellow edge, blocked rows a red edge, unprocessed rows none.

Mobile: queue becomes a list screen; tapping an item opens a full-screen draft with source as a collapsible section under it; actions sit in a bottom bar.

Import mapping:

```
+--------------------------------------------------------------+
| Map your columns                      Rows 42   Ready 31      |
| Your column        Groundwork field        Sample             |
| Product Name   ->  Title                   "Whirlpool W10..." |
| Mfr            ->  Brand                   "Whirlpool"        |
| Bullets        ->  Features (split on |)   2 features         |
| Dim            ->  Specs                   "dimensions: ..."  |
| Readiness: 31 ready, 8 warnings, 3 need input   [Fix hints]   |
|                                  [Generate 31 ready items]    |
+--------------------------------------------------------------+
```

## The signature interaction: trace

Numbers and identifiers in the draft carry underlines: solid green when found in the source, wavy red when not. Hover or keyboard focus on one highlights the exact source field and span with the trace color and scrolls it into view. A screen-reader label reads "11-3/4 found in specs, dimensions". This is the most important interaction to get right and the best thing to show in the demo video.

The second moment is the verify sweep: when a generation lands, the item's stripe edge draws top to bottom once (200 ms) and settles to its verdict color. No other entrance animations.

## States catalog

| State | Treatment |
|---|---|
| Loading | Skeleton rows with the stripe at 20 percent opacity. Never a blank screen |
| Empty queue | "Nothing to review. Import a catalog or try the sample." with two buttons |
| Cold start (Space waking) | Inline notice: "The model is waking up. First result can take up to a minute." progress is indeterminate, other actions stay usable |
| Quota exhausted | Meter at zero, explanation of reset time, buttons "Use cached results" and "Open sample catalog". No red error |
| Network error | "Could not reach the server. Your edits are saved on this device." with Retry |
| Validation error | Field-level message that says how to fix it |
| Blocked item | Red edge, label "Blocked: 12.38 is not in the source", button "Fix and re-verify" |
| Partial batch failure | Summary "6 of 8 generated. 2 failed to generate", retry only failed |

## Content design

Voice: plain, specific, calm. Sentence case. Active verbs. No exclamation marks. No em dashes or en dashes.

Vocabulary, used consistently: item, draft, verified, review, blocked, source, trace, approve, export. Do not mix "listing", "description" and "copy" in the UI; use "draft" before approval and "listing" after.

Examples:
- Button: "Approve", "Fix and re-verify", "Export 42 verified".
- Toast: "Approved. Undo" with a 10 second undo.
- Block reason: "Blocked: 12.38 is not in the source. The source says 12-7/8."
- Quota: "31 live runs left today. Resets at 05:00 your time."
- Empty export: "No verified items yet. Approve items in Review first."

## Visual system

### Color

Neutrals carry the interface; color is spent on meaning. Full tokens in design/globals.css.

| Role | Light | Dark | Use |
|---|---|---|---|
| Background (stainless) | #F3F5F7 | #0E1720 | App canvas |
| Surface (enamel) | #FFFFFF | #15222D | Panels, source and draft |
| Ink | #14212C | #E6EDF3 | Text |
| Muted text | #5A6978 | #8FA1B1 | Secondary text, 5.2:1 and 6.8:1 |
| Panel navy (primary) | #1B3A57 | #8DB8DE | Primary buttons, focus ring, links |
| Border | #D5DCE2 | #243445 | Structure |
| Verified | #1E7A3F on #E4F3E9, text #17602F | #4CC27A on #12301F | Verified state |
| Review | #E3B800 on #FFF6D1, text #6B4E00 | #F2C230 on #33290A | Needs a human look |
| Blocked | #B42318 on #FDECEA, text #8E1B12 | #FF7A70 on #3A1512 | Unsupported number |
| Stripe | #2FA55A and #F2C230 | #3DBB6B and #F2C230 | Signature only |
| Trace highlight | #D6E8F7 | #1F3A52 | Source field highlight |

Rules: verdict colors only appear with an icon (check, flag, octagon) and a word. The stripe appears on verified edges, the logo mark and the generation progress bar only. Charts use navy, steel blue, green, yellow and gray.

### Typography

- Archivo (variable, includes a width axis) for everything. Headings use a semi-expanded width (about 112 percent) for an industrial signage feel; body uses normal width. Tabular numerals on by default, which matters in a tool full of dimensions.
- IBM Plex Mono only for identifiers inside text and fields: part numbers, model numbers and dimensions. A mono face keeps O and 0, 1 and l apart, which is functional on a parts catalog. It is not used for labels or decoration.
- Scale (rem): 0.8125 meta, 0.9375 body, 1.0625 emphasis, 1.25 h3, 1.5 h2, 2 h1. Body line height 1.5. Line length under 75 characters in the draft panel.
- Load fonts with next/font/google and fallbacks: system-ui, sans-serif and ui-monospace.

### Shape, space, depth

- 4 px spacing grid. Radius 8 px for controls and panels, 4 px for chips. Not every element is a card: the review workspace uses dividers and panel regions, not stacked rounded cards.
- Depth through borders and surface tone, not shadows. One soft shadow only for popovers and menus.
- Icons: lucide-react, 1.5 px stroke.

### Motion

150 to 200 ms ease-out for state changes that answer a user action. One orchestrated moment: the verify sweep. Respect prefers-reduced-motion by replacing the sweep with an instant color change.

## Components to build (shadcn/ui as the base)

AppShell, QuotaMeter, StatusBadge (icon plus word), GroundEdge (row marker), SpecChip (identifier in mono), SourcePanel (field list with highlight), DraftText (renders trace spans), ChecksPanel, QueueList (virtualized above 100 rows), ReviewActions with keyboard hook, ImportMapper, ReadinessSummary, ExportSummary, EvalTable with filters, FailureCase, RoiCalculator, ThemeToggle, EmptyState, ErrorState, ColdStartNotice.

## Accessibility checklist

- WCAG AA contrast for text and UI components. Check both themes with a contrast tool.
- Verdicts use icon, word and color. Trace uses underline style, not color alone.
- Full keyboard access, visible focus ring, logical tab order, shortcuts documented in a help dialog and disabled while typing in inputs.
- Live regions announce generation progress and verdict changes politely.
- Minimum touch target 44 px on mobile.
- Respect prefers-reduced-motion and prefers-color-scheme; theme toggle overrides.
- axe checks in Playwright on landing, review, import, model pages.

## Responsive behavior

Desktop first for the review workspace (three regions). Tablet collapses the checks panel under the draft. Mobile uses a list to detail pattern. Tables scroll inside their own container; the page itself never scrolls sideways.

## Design critique (what was avoided and why)

- Cream background with terracotta accent, near-black with acid green, and a violet gradient hero are the common defaults. This palette comes from the subject: stainless, enamel, panel navy and earth-wire stripe.
- No eyebrow labels, no all-caps labels, no numbered section markers, no arrows on buttons.
- One memorable element (stripe and trace) instead of decoration everywhere.
- Mono type only where it prevents misreading, not as a "technical" costume.

## What a visitor should see in ten seconds

A real record next to a real draft, numbers underlined in green, one wavy red underline with a plain explanation, and a visible button that says "Try the sample catalog".
