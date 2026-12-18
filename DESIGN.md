---
name: Commerce Insights
description: A neutral online-shop analytics back office, built to be read from the back of a classroom.
colors:
  ink: "#1c2230"
  ink-soft: "#394258"
  muted-slate: "#566074"
  cool-ground: "#eef2f6"
  panel-white: "#ffffff"
  hairline: "#cdd4df"
  hairline-strong: "#a9b4c6"
  persimmon: "#c2410c"
  persimmon-deep: "#9a3412"
  persimmon-wash: "#fcebdd"
  rail-ink: "#1c2230"
  rail-text: "#eef0f6"
  rail-muted: "#aab2c5"
  data-teal: "#1f6f8b"
  ok-green: "#2e7d4f"
  bad-red: "#b3382c"
typography:
  display:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "40px"
    fontWeight: 600
    lineHeight: 1.1
    letterSpacing: "-0.005em"
  figure:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "44px"
    fontWeight: 600
    lineHeight: 1.05
    letterSpacing: "-0.01em"
  headline:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 600
    lineHeight: 1.2
  title:
    fontFamily: "Bahnschrift, DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui, sans-serif"
    fontSize: "23px"
    fontWeight: 600
    lineHeight: 1.2
  body:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, Arial, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Segoe UI Variable Text, Segoe UI, system-ui, -apple-system, Helvetica Neue, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 600
    lineHeight: 1.3
rounded:
  sm: "6px"
  md: "8px"
  lg: "10px"
  xl: "12px"
  pill: "99px"
spacing:
  xs: "6px"
  sm: "12px"
  md: "24px"
  lg: "28px"
  xl: "48px"
components:
  button-primary:
    backgroundColor: "{colors.persimmon}"
    textColor: "{colors.panel-white}"
    typography: "{typography.label}"
    rounded: "{rounded.md}"
    height: "48px"
    padding: "0 22px"
  button-primary-hover:
    backgroundColor: "{colors.persimmon-deep}"
  button-ghost:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "48px"
    padding: "0 22px"
  input:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    height: "48px"
    padding: "0 14px"
  panel:
    backgroundColor: "{colors.panel-white}"
    rounded: "{rounded.lg}"
    padding: "28px"
  readout-item:
    backgroundColor: "{colors.panel-white}"
    textColor: "{colors.ink}"
    typography: "{typography.figure}"
    padding: "24px 28px 26px"
  nav-link:
    textColor: "{colors.rail-muted}"
    rounded: "{rounded.md}"
    padding: "13px 14px"
  nav-link-active:
    backgroundColor: "{colors.rail-text}"
    textColor: "{colors.panel-white}"
  badge:
    rounded: "{rounded.pill}"
    typography: "{typography.label}"
    padding: "3px 12px"
---

# Design System: Commerce Insights

## Overview

**Creative North Star: "The Shop Back Office"**

A neutral online-shop analytics tool: a cool light ground, white panels, an ink navigation rail, and a single persimmon accent for action and selection. It is deliberately plain about its world. There is no mining, surveying or university theming anywhere in it (user decision); the product reads as the back office of an ordinary e-commerce business. Quiet chrome, loud data: the figures are the loudest thing on every page.

Everything is sized for a classroom projector. Body text is 17px, table and chart text 16px, headline figures 36 to 44px, with tabular numerals throughout. Chart text is drawn at real pixel size and redrawn on resize and zoom, so it never shrinks with the SVG. The system refuses the small-type grey SaaS dashboard.

**Key Characteristics:**
- Cool ground (#eef2f6), white panels, hairline rules; flat, no resting shadows
- One accent (persimmon) for buttons, links and row selection; data colour is a separate palette
- Large tabular figures in Bahnschrift, body in Segoe UI; system fonts only, offline
- 48px controls, 16px minimum text anywhere in the product (one 15.5px pill excepted)
- Rail 264px, content max 1360px

## Colors

A cool, low-chroma neutral field with one warm accent and a muted categorical data palette.

### Primary
- **Persimmon** (#c2410c): The only action and selection colour: primary buttons, brand mark, share-bar series 2. Hover is **Persimmon Deep** (#9a3412), also used for link text. **Persimmon Wash** (#fcebdd) is the clickable-row hover.

### Secondary
- **Data Teal** (#1f6f8b): First chart series, focus ring, significant correlation values, heatmap shading (rgba 31,111,139), modal bar fills.

### Neutral
- **Ink** (#1c2230): body text, table header rule, and the navigation rail ground.
- **Ink Soft** (#394258): descriptions and secondary body copy. **Muted Slate** (#566074): labels, hints, table headers.
- **Cool Ground** (#eef2f6): page background and the key-value tiles in the detail pop-up.
- **Panel White** (#ffffff): panels, inputs, readout cells, modal.
- **Hairline** (#cdd4df) and **Hairline Strong** (#a9b4c6): panel and row rules; control borders.
- **Rail Text** (#eef0f6) and **Rail Muted** (#aab2c5): text on the ink rail.

### Data and status
- Chart series order (charts.js): #1f6f8b, #c2410c, #b7791f, #5b7f2b, #7a4a8c, #2f5d9e, #b3382c, #64707d. Gridlines #c9d0dc.
- Order status: Delivered #2e7d4f, Shipped #2f5d9e, Paid #1f6f8b, Pending #b7791f, Cancelled #b3382c, Returned #64707d. Badges use tinted fills with dark text of the same hue.
- Positive and negative deltas use **OK Green** (#2e7d4f) and **Bad Red** (#b3382c).

### Named Rules
**The One Accent Rule.** Persimmon means "you can act here" or "this is selected". It is not used to decorate; it appears in charts only as one series among eight.

**The Status Is Never Colour Alone Rule.** Every status colour is paired with its word in a badge.

## Typography

**Display / Figure Font:** Bahnschrift (fallbacks DIN Alternate, Segoe UI Variable Display, Segoe UI, system-ui). A squared, engineered grotesque that gives numbers authority.
**Body Font:** Segoe UI Variable Text (fallbacks Segoe UI, system-ui, Helvetica Neue, Arial). Tabular numerals are on for the whole body.

### Hierarchy
- **Display** (600, 40px, 1.1, -0.005em): page title; 34px under 640px.
- **Figure** (600, 44px, 1.05, -0.01em): readout values; 36px on the statistics page, 40px and 32px at 1101 to 1500px widths. Correlation r uses 44px.
- **Headline** (600, 30px, 1.2): statistics section titles and detail pop-up title.
- **Title** (600, 22 to 23px, 1.2): panel headings and correlation card titles.
- **Body** (400, 17px, 1.55): copy; page description is 19px/1.5 in Ink Soft, capped at 62ch.
- **Label** (600, 16px, 1.3): table headers, readout labels, buttons, filter labels, badges.
- **Table and chart text** (16px; chart ticks weight 500 in #4a5468, axis titles 600 in #394258, donut centre value 34px Bahnschrift).

## Layout

Two-column shell: a sticky 264px ink rail and a fluid content column (max 1360px, padding 44px 48px). Panels stack with 24px gaps; chart grids and correlation grids are two equal columns with 24px gap. The readout strip is auto-fit at 230px minimum (a 1.5fr/1fr/1fr/1fr variant for the four-figure overview). Spacing rhythm is 4, 6, 10, 12, 14, 24, 28, 48px.

Breakpoints: at 1101 to 1500px the rail narrows to 232px and padding tightens (projector widths); at 1100px and below the rail becomes an off-canvas drawer behind a top bar and grids collapse to one column; at 640px padding drops to 16px and the four-figure strip stacks. Print hides navigation, filters and pagers for the statistics report.

## Elevation & Depth

Flat. Depth comes from tone and hairlines: white panels on the cool ground with a 1px border. The only shadows are on overlays.

**Shadow Vocabulary:**
- Detail pop-up: `0 30px 70px rgba(28,34,48,.35)` over a `rgba(28,34,48,.55)` scrim.
- Open mobile drawer: `0 0 60px rgba(0,0,0,.4)`.

### Named Rules
**The Flat Panel Rule.** Panels, readouts and tables carry no resting shadow; they are separated by 1px hairlines.

## Shapes

Gently rounded and consistent: 10px panels and the readout strip, 12px modal, 8px controls, tiles and nav links, 6px share-bar segments, 4px swatches, full pill (99px) for badges and method pills. Hairline 1px rules; controls use a 1.5px border. The readout strip is one bordered panel divided by 1px gaps rather than separate cards.

## Components

### Buttons
Solid persimmon primary: 48px high, 22px side padding, 8px radius, 600 16px label, optional 20px line icon; hover Persimmon Deep; disabled 45% opacity. **Ghost** is white with a Hairline Strong border and a ground-coloured hover. **Icon button** is a 48px square ghost.

### Inputs
White, 48px high, 1.5px Hairline Strong border, 8px radius, 16px text; hover darkens the border to Muted Slate. Search grows from 260px. Focus: 3px Data Teal outline with 2px offset on content, white on the rail.

### Navigation
Ink rail with brand mark (42px persimmon tile, 10px radius) and 17px links with 24px SVG line icons. Inactive Rail Muted; hover a 7% white wash; active a 13% white wash, white 650 text and a light-orange icon (#ffb184). A status note sits at the rail foot.

### Readout strip (signature)
One bordered white panel of hairline-divided cells: 16px muted label, 44px Bahnschrift figure, 16px hint. Always shows the number first and its method or period beside it.

### Share bar and legend (signature)
A 60px tall bar of 3px-separated 6px-radius segments in the data palette, with a large auto-fill legend of swatch, name, share and amount at 17px.

### Charts
Hand-drawn SVG, transparent, with #c9d0dc gridlines, 16px ticks, direct value labels on bars, 16px legend swatches with 4px radius, and a 75% opacity hover.

### Tables
16px, 12px/16px cell padding (15px rows), 2px ink rule under muted headers, 1px hairline rows, #f6f8fb hover; clickable rows hover Persimmon Wash and underline the link cell. Heatmap cells shade Data Teal from 6% to 62% alpha with ink text. 40px rounded product thumbs hold line icons.

### Badges and pills
Pill-shaped tinted fills (delivered/in stock green, paid blue-teal, shipped blue, pending/low stock amber, cancelled/out of stock red, returned slate) with dark same-hue text.

### Detail pop-up
Centered white card up to 860px, 12px radius, 36 by 40px padding, key-value tiles on Cool Ground, 12px rounded bar rows, review rows divided by hairlines.

## Do's and Don'ts

### Do:
- **Do** keep body at 17px and table and chart text at 16px or larger; draw chart text at real pixel size and redraw on resize.
- **Do** keep persimmon (#c2410c) as the only action colour and use Persimmon Deep (#9a3412) for text links.
- **Do** put big tabular figures in Bahnschrift at 36 to 44px and name the method beside them.
- **Do** separate surfaces with 1px hairlines (#cdd4df) and 10px radius panels.
- **Do** keep controls at 48px and honour `prefers-reduced-motion`.

### Don't:
- **Don't** add mining, surveying or university-themed styling; the look stays a neutral e-commerce tool.
- **Don't** add resting shadows to panels or cards; shadows belong to overlays only.
- **Don't** use the persimmon accent for decoration or for status.
- **Don't** shrink chart or table text below 16px or scale chart text with the SVG.
- **Don't** load web fonts, CDN scripts or icon packages; fonts are system, icons are inline SVG.
