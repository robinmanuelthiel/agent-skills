# Design rules

Version: 2 (30 December 2026)

IDs are never reused. "Check" lists what to look for. "Exception" says when the rule does not count.

## R: Remove first

### R1 Everything must earn its place
Every element, text, screen and confirmation needs a reason. If the page works without it, leave it out.
- **Check:** a box that repeats what the user just selected; a "Done" button that does nothing; a preview of an action that can be undone; a separate screen for a state that is already visible elsewhere.

### R2 Short text, or no text
Write the shortest text that is still clear. No help text for things the interface already shows. No technical details (hashes, internals) in user texts.
- **Check:** can the sentence go? Can a tooltip hold it? Is a word repeated by the icon ("Starts Feb" next to a calendar)?
- **Exception:** text stays when it explains a consequence, a locked field or a rule that nobody can guess (T3).

### R3 Say it once
One piece of information has one place on a screen. Combine sections about the same thing.
- **Check:** the same person, status or label twice in a panel; two dialogs that do the same job.

### R4 Rare actions go into a menu
Frequent actions are visible. Rare and destructive ones go into the overflow menu, always at the same place. Don't spend space on every page for something used once a month.
- **Exception:** for an important action, a second way is fine. A clickable name alone is too hidden to be the only way.

### R5 Undo instead of asking
Don't confirm what can be undone. Confirm only what can't be undone, or what has a side effect the user can't see. Then name exactly that effect.

## C: Consistent everywhere

### C1 Similar things look and work the same
Solve the same kind of problem the same way everywhere: choosing a person, editing a name, deleting, filtering, showing a status. What people learn on one screen must be true on the next. A difference in look or behavior needs a difference in meaning.
- **Check:** find the nearest relatives of the new element in the app and compare them side by side: look, words, position, keyboard, animation, empty and error state.
- **Exception:** when the new solution is better, change the old places too. Don't keep two ways.

### C2 One pattern becomes a standard
When a question of style comes up the second time (tooltips, optional fields, links), decide it once, write it down, and apply it everywhere.

### C3 Same structure for the same kind of page
Detail views of related objects have the same sections in the same order, with the main action in the same place.

### C4 One name for one thing
Use one word for each concept, in the user's language, also in menus and messages. Two different actions never have the same label on one screen.
- **Check:** a page action for all items and an action for one item with the same label.

### C5 Build with shared components
Everything that appears in more than one place, or probably will, is one shared component: badge, person label, picker, progress bar, tooltip, list row, dialog, side panel, empty state. Screens put components together, they don't draw their own version. So one change arrives everywhere, and there are no almost equal copies.
- **Check:** before building, search for a component that does the job. If it nearly fits, extend it with a clear option. Search for copied markup and for one-off colors, sizes or spacing in a screen.
- **Check:** the same component is used in every size and place: table, card, panel, dialog.
- **Exception:** don't force different things into one component because they look alike today. If it needs many options to fit both, they are two components.

## L: Layout and alignment

### L1 Things in a row share a line
Text, icons, bars, badges and numbers in a row are centered on the same line. In a list they also line up from row to row. A component keeps its height, with or without its optional parts.

### L2 Balance for the eye, not only for the numbers
Space above and below content looks equal. Badges don't touch text. Nothing sticks to a border. If it is right in pixels but looks wrong, it is wrong.

### L3 No jumps
The layout doesn't move when a value changes, a field appears or something is removed. Show a field that is not available yet as disabled. Don't move the focus or the view without a reason.

### L4 Group by meaning
What belongs together stands together, in clear sections. An action stands next to what it changes. Fields in one form have the same width.

### L5 Calm surfaces
No box inside a box, no gray on gray, no line between every row. Use space first, then a light background, then a line.

## V: Visual meaning

### V1 Color has one meaning
Don't use a color that says something else: yellow is a warning, red is an error, the accent color is not decoration. Color never stands alone, a label or an icon supports it.

### V2 Weight follows importance
Loud is only what the user must notice. What is planned, external or inactive steps back, in a way that is different for each state. Secondary actions are quiet.
- **Check:** squint at the screen. Is the first thing you see the most important one?

### V3 An icon must be understood without help
Use an icon only when most people would guess it. It shows this exact action or state, not something close to it. The same icon always means the same thing.
- **Check:** ask what else it could mean. A plus next to a person can mean "add a person" or "add someone below this person". A raised hand is not "changed by hand".
- When no icon works, use a very short text or sign instead.
- An icon alone always has a tooltip and an accessible name.

### V4 The type of an object is always visible
When objects of different types stand in one list, panel or dialog, each has its own icon and color. The header of a dialog says what it is about.

## T: The user understands what happens

### T1 Labels say what happens
A button names the action and its object. If the user has to think about what it does, the label is wrong.

### T2 Show the result
When input has an effect somewhere else, show the effect and say that it is a preview.

### T3 Explain what is blocked, changed or not counted
A locked, skipped, overwritten or excluded item is marked at its place. The reason is one hover or tap away, in one or two sentences.

### T4 Save quietly, speak up on errors
Changes show at once and are saved in the background. No save button and no "Saved" message in panels. An error stands at the field, with a way to try again.

## M: Motion

### M1 What opens or changes, moves
Panels, menus, sidebars, legends and switches have a short, soft animation. Closing is animated like opening. Nothing pops or jumps.

### M2 Motion explains, it doesn't entertain
Things move from where they were to where they are now. A dragged object leaves its place and follows the pointer, with everything that belongs to it. A failed drop glides back. The drop area is large, and the placeholder has the size of the object.

## S: States and edge cases

### S1 Design all states
Empty, hover, focus, selected, disabled, error, done, late, more than done. Also: what comes after creating it, how to edit it, how to get it back.

### S2 Design with extreme content
Long names, one more item than fits, many items, no items, a second line. Decide how it breaks: wrap, shorten with "…", or "+3".

### S3 Light, dark, small screen, touch
Check both themes and a narrow width. Nothing important is only reachable with hover.

## Changelog

- 2: C1 now covers behavior and similar problems, not only looks. New rule C5 about shared components.
- 1: first version, from the design feedback on one business app.
