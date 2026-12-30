# House style

Default values for a new app without its own design system. A product's own spec wins.

## Look
- Business-like and modern, never playful. shadcn/ui as the base, Lucide icons with thin lines.
- One accent color. The dark theme is a very dark blue-gray, not black.
- Sensitive content: a light tint of the accent color. Not yellow, not red, not an inverted block.
- States of a card: not active yet is faded, external has a striped background and a small tag, empty has a dashed border.

## Motion
- 200 ms, `cubic-bezier(0.2, 0.8, 0.2, 1)`. Closing is animated like opening.
- Drag and drop: the object leaves its place and follows the pointer, with everything that belongs to it. A failed drop glides back. The drop area is large, the placeholder has the size of the object.

## Tooltips
- Black with white text, reversed in dark. Small arrow, centered below the element, above only when there is no room.
- Opens after 0.3 seconds, at once with keyboard focus. Short text, no links or buttons. Never the tooltip of the browser.

## Links and buttons
- A link in a text: underlined, text color, a bit bolder. Not the accent color.
- A clickable row: light background on hover, no underline.
- "Try again" at an error: underlined text in the red of the error, not a button.

## Forms
- Optional fields have a small gray "Optional" at the right end of the label row. All other fields are required.
- Dates have a date picker. Known values have autocomplete, with "add new" in the same list.
- A field that is not available yet is shown disabled, not hidden.
- A checkbox for a group shows a minus when only some items are selected.
- Side panels save by themselves. Dialogs have buttons.

## Menus and pages
- Three vertical dots at the top right for the page. Three horizontal dots for one object.
- Archive in the menu, delete only in the archive. What can't be undone says "This cannot be undone."
- A frequent question before an action has "Don't show this again", and a way to turn it back on in the settings. Not for actions that can't be undone.

## Text
- Simple words, short sentences, for readers who are not native speakers. No long dashes.
- Sentence case for titles, buttons and labels, not Title Case.
- Short dates ("Feb 27") where space is small.
- Everything is made for all languages of the app from the start.
