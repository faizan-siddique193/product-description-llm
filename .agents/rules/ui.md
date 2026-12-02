# UI rule

Follow docs/03-ui-ux-design-system.md. Short version:

- Use tokens from design/globals.css. Light and dark themes both ship.
- The ground stripe (diagonal green and yellow) is the one signature element. Use it only for verified state edges, the brand mark and the verify progress bar. Do not use it as decoration.
- Verdict colors carry meaning only: green verified, yellow review, red blocked. Never use them for decoration. Never rely on color alone: pair with an icon and a text label.
- Numbers in generated text: solid green underline if found in the source, red wavy underline if not. Hover or focus a number to highlight its source field.
- Identifiers (part numbers, model numbers, dimensions) use the mono face so O and 0 are distinguishable. Nothing else uses mono.
- Avoid: all-caps labels, eyebrows above headings, middle-dot meta strings, arrows appended to button text, identical rounded cards for everything, gradient washes, fade-and-slide on every section.
- Copy: sentence case, plain verbs, buttons say what happens ("Approve", "Export 42 verified"). Errors say what happened and what to do. Empty states invite an action.
- Motion only answers a user action. One orchestrated moment is allowed: the verify pass sweeping the stripe across a row.
