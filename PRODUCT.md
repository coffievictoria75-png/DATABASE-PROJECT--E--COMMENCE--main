# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
Primary: a lecturer and classmates (markers) watching a live demonstration on a projector in a university classroom (UMaT, MA/SD mini project, Group 8). Text must read from the back of a room. Secondary, as the story told in the demo: the owner of a Ghanaian online shop who opens this on a laptop to understand revenue, customers and what to recommend.

## Product Purpose
E-Commerce Database and Product Recommendation Analytics System: a MySQL database plus a Flask site that turns 12 months of orders (GHS) into answers: revenue trend, best products, customer segments, recommendations, and a statistics page (regression and forecast, correlation, hypothesis tests). Success: markers grasp each result within seconds and can see the analysis is rigorous.

## Positioning
A single, read-only analytics site where every figure traces to SQL and a statistical method that is named on the page. It shows the method, not just a chart.

## Operating Context
Demoed live in about five minutes, then marked from the report and a recorded run. Runs locally on Flask at 127.0.0.1:5000; must work offline (no CDN). Data is simulated and reproducible; currency is Ghana cedi (GHS).

## Capabilities and Constraints
Seven pages: Overview, Products, Customers, Orders, Analytics, Statistics, Recommendations. Plain HTML/CSS/JS, hand-drawn SVG charts (`frontend/assets/charts.js`), no build step, no external fonts or scripts. All existing behaviour (filters, paging, pop-ups, CSV export, print) must survive a visual change.

## Brand Commitments
No existing brand beyond the project name. Colours are free to change (confirmed by the user). The result must not look like a generic SaaS dashboard template (confirmed).

## Evidence on Hand
Real data in MySQL (200 customers, 40 products, 1,500 orders, 800 reviews, simulated). Findings quoted in `docs/TECHNICAL_REPORT.md`.

## Product Principles
1. Legible at projector distance beats dense.
2. Name the method next to the number (the test, the model, the n).
3. Every figure is traceable to the database.
4. Quiet chrome, loud data.

## Accessibility & Inclusion
Projector and glare conditions: strong contrast and large text are required. Keyboard-usable controls.
