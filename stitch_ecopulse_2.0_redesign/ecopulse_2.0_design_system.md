---
name: "EcoPulse 2.0"
description: "Dark forest environmental intelligence design system for hyperlocal monitoring, H3 spatial risk mapping, and transparent prototype stress indices."
---

## Overview

EcoPulse 2.0 is a dark forest environmental intelligence platform designed for clarity, scientific transparency, and calm situational awareness. Built for residents, environmental researchers, and outdoor planners, the interface pairs deep obsidian-forest surfaces with crisp emerald data accents and strict data-provenance labeling (`Measured`, `Modelled`, `Forecast`, `Unknown`). Every view prioritizes scannability, explicit `"Not available"` empty states rather than misleading zeros, and clear non-medical disclaimers.

## Colors

The palette is anchored in deep forest-obsidian canvases (`#070c0a`) and layered pine surfaces (`#0d1714`, `#111e19`, `#162620`) that reduce glare during prolonged environmental monitoring. Primary emerald (`#10b981`, `#34d399`) marks active navigation, verified states, and live telemetry highlights. Warning amber (`#f59e0b`) and alert rose (`#f43f5e`) are strictly semantic, reserved for elevated stress indices, prototype notices, and air/heat alerts.

- **Canvas & Surfaces:** Deep forest-black background (`#070c0a`), primary shell surface (`#0d1714`), card surface (`#111e19`), and interactive hover/elevated surface (`#162620`).
- **Borders:** Hairline forest-slate borders (`#1d2c25` subtle, `#21322b` strong) define card boundaries without heavy drop shadows.
- **Text Hierarchy:** Crisp sage-white (`#dbe7e1`) for primary readings and headings; muted lichen (`#8ba79a`) for metadata, timestamps, and source attributions.
- **Semantic Accents:** Emerald (`#10b981` / `#34d399`) for primary actions and healthy/low states; amber (`#f59e0b`) for moderate/prototype warnings; rose (`#f43f5e`) for high/very-high risk alerts.

```yaml
colors:
  canvas: "#070c0a"
  surface: "#0d1714"
  surface-card: "#111e19"
  surface-hover: "#162620"
  on-surface: "#dbe7e1"
  on-surface-muted: "#8ba79a"
  border-subtle: "#1d2c25"
  border-strong: "#21322b"
  primary: "#10b981"
  on-primary: "#002113"
  primary-bright: "#34d399"
  primary-container: "#003824"
  on-primary-container: "#6FFBBE"
  warning: "#f59e0b"
  on-warning: "#2A1700"
  warning-container: "#2A1700"
  on-warning-container: "#FFDDB8"
  alert: "#f43f5e"
  on-alert: "#40000D"
  alert-container: "#40000D"
  on-alert-container: "#FFDADB"
```

## Typography

EcoPulse 2.0 uses a three-role technical type system: **Red Hat Display** for geometric, authoritative section headings and large numeric readings; **Commissioner** for clean, high-legibility UI copy and guidance; and **Spline Sans Mono** for H3 hex IDs, coordinates, rule IDs, timestamps, and tabular telemetry figures.

```yaml
typography:
  display-lg:
    fontFamily: "Red Hat Display"
    fontSize: 48px
    fontWeight: 700
    lineHeight: 52px
    letterSpacing: -0.5px
  display-lg-mobile:
    fontFamily: "Red Hat Display"
    fontSize: 32px
    fontWeight: 700
    lineHeight: 36px
    letterSpacing: -0.25px
  headline-lg:
    fontFamily: "Red Hat Display"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Red Hat Display"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: 0px
  title-lg:
    fontFamily: "Commissioner"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-md:
    fontFamily: "Commissioner"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 22px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Commissioner"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 24px
    letterSpacing: 0px
  body-md:
    fontFamily: "Commissioner"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Commissioner"
    fontSize: 13px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Commissioner"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0.1px
  label-md:
    fontFamily: "Commissioner"
    fontSize: 12px
    fontWeight: 600
    lineHeight: 16px
    letterSpacing: 0.25px
  label-sm:
    fontFamily: "Spline Sans Mono"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.2px
  mono-md:
    fontFamily: "Spline Sans Mono"
    fontSize: 13px
    fontWeight: 500
    lineHeight: 18px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop views use a persistent `288px` left navigation sidebar paired with a fluid main workspace (`max-w-7xl`), a unified slim location bar header, and a persistent global `"Not a medical tool"` footer. Mobile views collapse the sidebar into a single-row topbar with a menu toggle and a 5-item bottom navigation bar (`Home`, `Monitor`, `Map`, `Actions`, `More`). Spacing follows a strict 4px/8px grid.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 24px
  gutter-xl: 32px
  section: 40px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy is established through tonal surface stepping (`#070c0a` canvas -> `#0d1714` shell -> `#111e19` cards -> `#162620` hover/active states) combined with crisp `1px` borders (`#1d2c25` and `#21322b`). Heavy drop shadows and neon glow blobs are avoided so telemetry and spatial data remain the focal point.

## Shapes

Cards, panels, and map containers use generous, structured radii (`12px` to `16px`) for a modern scientific instrument feel, while status pills, provenance badges (`Measured`, `Modelled`, `Forecast`), and location bar pills use full pill rounding (`9999px`).

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 20px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are crisp and functional: interactive controls respond within `120ms` for hover and active states, while popovers and drawers enter over `200ms` with ease-out deceleration. Nothing loops or pulses decoratively.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
```

## Voice & Content Strategy

- **Tone:** Calm, transparent, empirical, and non-alarmist.
- **Provenance & Honesty:** Every environmental metric displays its source name, timestamp, and `Measured` / `Modelled` / `Forecast` / `Unknown` badge. Missing values always read `"Not available"`—never `0`.
- **Non-Medical Boundary:** Preserve `"Prototype index. Not a validated or medical score."` on CSI and `"Not a medical tool"` in the global footer. Never include personal medical diagnosis widgets or user login/signup chrome.

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Alert** → `@components/alert.html` — `alert-info`
- **Badge** → `@components/badge.html` — `badge-numeric`, `badge-dot`
- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
