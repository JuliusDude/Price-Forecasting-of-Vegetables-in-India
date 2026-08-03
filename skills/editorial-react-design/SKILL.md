---
name: editorial-react-design
description: Generalized engineering skill for designing and building bespoke, editorial-grade React web applications, dashboards, and data-dense platforms. Enforces a disciplined design system with a 3-type typography triad (Serif/Sans/Mono), strict Anti-Slop filters, a single-risk signature visualization rule, Lenis momentum scrolling, Framer Motion line masks, and dark mode state management. Activate this skill when asked for editorial web designs, data forecasting dashboards, publication-grade interfaces, or bespoke React web apps.
---

# Editorial React Web Design Skill

A reusable methodology for constructing bespoke, publication-grade React applications that make users trust data outputs enough to act on them.

---

## 1. Core Principles & The "Single Job" Rule

Every editorial application must be designed around **the single core output the user needs to act on** (e.g., a price forecast, grid load prediction, risk index, or supply metric) rather than generic marketing taglines.

### Key Rules
1. **The Single Risk Rule**: Take exactly **one deliberate, justified visual risk** (e.g., a live-fanning confidence band chart, an animated topology, or an out-of-sample validation changelog). Cut all other UI back to quiet, disciplined elements.
2. **The Accent Color Budget Rule**: The loudest accent color (`--gold` or `--accent`) must be spent on **one primary figure per screen** (the headline earned output). Do not let it leak into background pills or decorative borders.
3. **Plain Language Copy Rule**: Use plain active verbs, sentence case, and exact quantitative units. Prohibit marketing fluff words (*"revolutionize," "empower," "cutting-edge," "seamless," "AI-driven"*).

---

## 2. Universal Anti-Slop Filter Protocol

Before writing layout or component code, audit design decisions against these forbidden defaults:

| Forbidden AI-Slop Pattern | Correct Editorial Choice |
| :--- | :--- |
| **Cream + Clay Accent (`#D97757`)** | Curated palette with deep forest/slate brand green (`#204A38`), muted sage (`#7C9C7F`), and warm gold (`#B8872E`). |
| **Near-Black + Acid-Green** | Balanced dark mode with deep emerald-black background (`#0F1613`), soft cream text (`#ECE7D9`), and muted gold accents. |
| **Broadsheet Hairline Dense Columns** | Generous grid spacing with clear visual hierarchy and responsive containers. |
| **Inter / Poppins Only** | Typography Triad: Organic Serif for headlines/numbers, Clean Sans for body, Tabular Mono for data. |
| **Glassmorphism / Frosted Glass Cards** | Solid surface cards (`var(--surface)`) with clean 1px structural borders (`var(--border)`). |
| **Fake Badges & Decorative Numbers** | Direct download CTAs show real specs (v{ver} · {size}); numbers `01/02` used only for true sequential steps. |

---

## 3. Design System & Token Architecture

### Typography Triad
- **Serif (Headlines & Big Numbers)**: e.g., *Fraunces*, *Newsreader*, *Playfair*. Numbers feel earned, not generated.
- **Sans (Body & UI Controls)**: e.g., *IBM Plex Sans*, *Geist*, *Inter*. Clear, legible interface typography.
- **Mono (Data, Metrics & API)**: e.g., *IBM Plex Mono*, *JetBrains Mono* with `tabular-nums`. Ensures numerical alignment.

### Color Tokens Template (`src/index.css`)
```css
:root {
  --bg: #F6F2E7;          /* Warm Editorial Background */
  --surface: #FFFFFF;     /* Solid Surface Card */
  --ink: #1C231E;         /* Deep Charcoal Primary Ink */
  --ink-2: #5C6659;       /* Muted Secondary Ink */
  --border: #E3DDCB;      /* Structural Border */
  --brand: #204A38;       /* Core Brand Color */
  --sage: #7C9C7F;        /* Secondary Muted Color */
  --gold: #B8872E;        /* Loudest Accent (Primary Metric Only) */
  --positive: #4C7A52;    /* Metric Positive */
  --negative: #B85C42;    /* Metric Negative */

  --font-serif: "Fraunces", Georgia, serif;
  --font-sans: "IBM Plex Sans", sans-serif;
  --font-mono: "IBM Plex Mono", monospace;
}

.dark {
  --bg: #0F1613;          /* Dark Emerald Background */
  --surface: #171F1A;     /* Dark Surface Card */
  --ink: #ECE7D9;         /* Soft Cream Primary Ink */
  --ink-2: #93A090;       /* Muted Secondary Ink */
  --border: #2A342D;      /* Dark Structural Border */
  --brand: #3E8B63;       /* Emerald Brand Accent */
  --sage: #8FB08F;        /* Pale Sage */
  --gold: #E0AC4C;        /* Loudest Dark Accent */
}
```

---

## 4. Reusable Component Patterns

### Pattern A: Line-Mask Text Reveal (`LineMask`)
```jsx
import { motion } from "framer-motion";

export function LineMask({ children, delay = 0 }) {
  return (
    <span className="inline-block overflow-hidden pb-[0.15em] -mb-[0.15em]">
      <motion.span
        className="inline-block will-change-transform"
        initial={{ y: "110%" }}
        animate={{ y: "0%" }}
        transition={{ duration: 1.1, ease: [0.7, 0, 0.15, 1], delay }}
      >
        {children}
      </motion.span>
    </span>
  );
}
```

### Pattern B: Interactive Confidence Fan Chart (SVG)
Renders observed historical series ($t_{\text{obs}}$) as a solid line, forecasted trajectory ($t_{\text{fc}}$) as a dashed line, and a shaded polygon region for upper/lower confidence bounds.
- Refer to [references/svg_chart_architecture.md](references/svg_chart_architecture.md) for full coordinate mapping and polygon math.

### Pattern C: Technical Validation Audit Changelog Table
Presents empirical model metrics (e.g. MAPE, RMSE, MAE, latency) as a transparent changelog rather than marketing claims.
- Refer to [references/animation_patterns.md](references/animation_patterns.md) for full table code.

### Pattern D: Direct Binary / APK Sideload CTA
For direct file downloads (APKs, CLI binaries, Desktop packages):
- Display exact specs: `Download {Format} · v{version} · {size}`.
- Include plain installation notice without fake app store badges.

---

## 5. Implementation & Verification Workflow

1. **Stack Setup**: Install `framer-motion`, `lenis`, `lucide-react`, `tailwindcss`.
2. **Token Definition**: Configure CSS variables and typography rules in `index.css`.
3. **Core Motion Hooks**: Initialize `useLenis`, `scrollToSection`, `useTheme`.
4. **Hero Construction**: Build Hero headline with `LineMask` and core metric in Serif using `--gold`.
5. **Chart & Selector Grid**: Wire interactive domain selectors to custom SVG chart.
6. **Validation**: Run `npm run build` to confirm zero compilation or lint errors.
