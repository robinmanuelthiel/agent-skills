---
name: app-design
description: Opinionated UI rules and a default house style for business web apps, learned from real design feedback - remove what is not needed, short texts, similar things solved the same way, shared components instead of copies, icons people understand, exact alignment, soft animations, complete states. Use before designing or changing any screen, dialog, component, icon, animation or UI text in an app, mockup or design canvas, and when building UI in code, even if the user only asks for a feature that has a UI. Also use to review a design or a running UI, and in learning mode when the user gives design feedback and wants the rules updated.
license: MIT
---

# App Design

Three modes:

- **Design mode**: design or build UI that follows the rules from the first draft.
- **Review mode**: check a design or a running UI.
- **Learning mode**: turn new feedback into better rules.

Always read `references/rules.md` fully. Read `references/house-style.md` when the product has no design rules of its own, or when they leave a question open.

**Order of authority:** what the user says now, then the product's own spec and design system, then the rules, then the house style. If a rule and the product's spec don't agree, follow the spec and say so.

## Design mode

1. **Look first.** Find the components, icons, words and patterns the product already has, and how it solves similar problems. Reuse them (rules C1 and C5). Say which existing components you use, and which new ones you need and why.
2. **List what each screen needs**, and remove what nobody asked for (rule R1). Don't draw extra screens or invent features. Name an idea in one line instead.
3. **Design with extreme data**, not only with the nice example (rule S2).
4. **Check yourself before showing it.** Render it, look at the picture, and go through every rule. Fix what you find.
5. **For a new icon, a new control or a visual marker, show 3 to 5 options side by side**, in their real place and size, with your recommendation. For everything else, decide yourself.
6. **After a decision, clean up.** Remove the losing options, and apply the choice everywhere the same thing appears: other screens, dark theme, all languages, the spec.

**When code is built from an approved design,** passing tests say nothing about how it looks. Put the design and the running app next to each other, compare them region by region, and fix every difference that is not a written decision. Report a screen that was not compared as open, never as done.

## Review mode

Go through every rule. Group repeats into one finding. Order by how much it hurts the user of the app. For each finding: where, what is wrong, a concrete fix. Say which findings are a matter of taste.

## Learning mode

The rules live in the source repository of this skill. An installed copy is replaced by the next update, so never change it. Work in a clone of the source repository, and offer a pull request.

1. Collect only the user's own feedback, with the element it belongs to. A comment means nothing without its place.
2. Sort each piece: **hit** (a rule exists), **refinement**, **gap** (new rule), **house style** (a taste value), **product only** (belongs in that product's spec), or **noise**.
3. Generalize. A rule must also make sense in a completely different app. No product names, people or quotes: the source repository can be public.
4. Look for changes of mind. If the user went back on a decision, learn from the final state, not from the first comment.
5. Prefer changing a rule over adding one. Above about 30 rules, propose merges.
6. Show the change list and wait for approval before changing the files. Then raise the version and add one line to the changelog.
