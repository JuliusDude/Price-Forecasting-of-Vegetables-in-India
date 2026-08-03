---
name: editorial-react-design
description: Complete engineering skill for designing and building editorial-grade React applications using Framer Motion, Lenis smooth scrolling, custom SVG data visualizations, Tailwind design tokens, and dark mode state management. Activate this skill when tasked with creating modern, high-aesthetic web pages or applications requiring line-mask text reveals, scroll parallax, Lenis momentum scrolling, or custom charts.
---

# Editorial React Web Application Skill

This skill provides a comprehensive, step-by-step engineering framework for constructing high-aesthetic, editorial-grade React applications. It codifies the design principles, tool selections, animation strategies, and architectural patterns extracted from production models.

---

## 1. Tool Selection & Tech Stack Strategy

When building or revamping an application with an editorial/financial identity, standard default UI components (like generic Bootstrap or basic Tailwind buttons) must be avoided. Select the following specialized stack:

| Category | Primary Library / Tool | Selection Rationale & Role |
| :--- | :--- | :--- |
| **Framework** | React + Vite | Fast HMR, ESM build performance, and modular component architecture. |
| **Animation Engine** | `framer-motion` | Precision motion for line-mask text reveals, scroll parallax, viewport reveals, and SVG clipPath animation. |
| **Momentum Scroll** | `lenis` | Smooth inertia momentum scrolling to create a luxury editorial feel. |
| **Styling & Tokens** | Tailwind CSS + CSS Variables | HSL/Hex CSS variables for theme switching (`--brand`, `--gold`, `--sage`, `--ink`), styled utility classes, and grain texture overlay. |
| **Icons** | `lucide-react` | Clean, stroke-based minimal vector icons. |
| **Typography** | Google Fonts (*Fraunces*, *IBM Plex Sans*, *IBM Plex Mono*) | Serif for editorial headlines, sans for UI body, tabular mono for technical metrics & dates. |

---

## 2. Design System & Token Architecture

### Color Palette Tokens (`src/index.css`)
Define CSS variables in `:root` and `[data-theme="dark"]` / `.dark` to support fluid mode switching:

```css
:root {
  --bg: #f6f2e7;          /* Warm Editorial Cream */
  --surface: #ffffff;     /* Clean Surface White */
  --ink: #1c231e;         /* Deep Charcoal Ink */
  --ink-2: #5c6659;       /* Muted Sage-Ink */
  --border: #e3ddcb;      /* Subtle Warm Border */
  --brand: #204a38;       /* Forest Green Brand */
  --sage: #7c9c7f;        /* Soft Sage Green */
  --gold: #b8872e;        /* Warm Gold Accent */
  --positive: #4c7a52;    /* Muted Positive Green */
  --negative: #b85c42;    /* Terracotta Negative */
  
  --font-serif: "Fraunces", Georgia, serif;
  --font-sans: "IBM Plex Sans", sans-serif;
  --font-mono: "IBM Plex Mono", monospace;
}

.dark {
  --bg: #0f1613;          /* Dark Emerald Black */
  --surface: #171f1a;     /* Dark Surface Green-Black */
  --ink: #ece7d9;         /* Soft Cream Ink */
  --ink-2: #93a090;       /* Muted Olive Ink */
  --border: #2a342d;      /* Dark Border */
  --brand: #3e8b63;       /* Vibrant Emerald Brand */
  --sage: #8fb08f;        /* Pale Sage */
  --gold: #e0ac4c;        /* Bright Gold Accent */
}
```

### Grain Texture Overlay
Inject subtle SVG fractal noise over the background to give a tactile, printed paper feel:

```css
.grain::before {
  content: "";
  position: absolute;
  inset: 0;
  pointer-events: none;
  opacity: 0.05;
  mix-blend-mode: multiply;
  background-image: url("data:image/svg+xml;utf8,<svg viewBox='0 0 200 200' xmlns='http://www.w3.org/2000/svg'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/></filter><rect width='100%' height='100%' filter='url(%23n)' opacity='0.85'/></svg>");
}
```

---

## 3. Step-by-Step Implementation Workflow

### Step 1: Initialize Project & Install Dependencies
```bash
npm install framer-motion lenis lucide-react tailwindcss postcss autoprefixer
```

### Step 2: Implement Hooks (`src/lib/crofuHooks.js`)
Create hooks for Lenis smooth scroll inertia and dark mode persistence.
- Refer to [references/animation_patterns.md](references/animation_patterns.md) for full hook definitions (`useLenis`, `scrollToSection`, `useTheme`, `toggleTheme`).

### Step 3: Construct High-Precision SVG Visualization
Instead of generic charting defaults, construct custom SVG components using Framer Motion `clipPath` reveals.
- Refer to [references/svg_chart_architecture.md](references/svg_chart_architecture.md) for coordinate mapping formulas and confidence band polygon generation.

### Step 4: Build Animated UI Components
1. **Line-Mask Headline Reveals**: Wrap editorial headline strings in `LineMask` components (`y: "110%"` to `y: "0%"`).
2. **Editorial Marquee Banner**: Infinite horizontal scrolling ticker with crop names, units, and model tags.
3. **Commodity & Market Selection Cards**: Interactive grid displaying crop indices (`01`–`04`), model badges (`ARIMA`/`XGBoost`), live price, and gold active borders.
4. **Walk-Forward Accuracy Audit Table**: Data table displaying evaluation metrics (MAPE, RMSE, MAE) formatted with tabular mono numbers (`font-mono tabular`).
5. **REST API & APK Download Sections**: Code block previews and direct APK download cards.

---

## 4. Progressive Disclosure References

For detailed code blueprints and mathematical formulas, inspect:
- [references/animation_patterns.md](references/animation_patterns.md) — Code templates for `LineMask`, `useLenis`, `scrollToSection`, and viewport `Reveal`.
- [references/svg_chart_architecture.md](references/svg_chart_architecture.md) — Mathematical formulas for SVG coordinate transformation and confidence polygon paths.

---

## 5. Quality Verification Checklist

Before declaring completion of any web revamp or creation task, verify:
- [ ] **Compilation**: `npm run build` exits with code 0 without PostCSS or ES module errors.
- [ ] **Typography**: Serif (*Fraunces*) is used for headlines, Mono for data numbers (`tabular-nums`), and Sans for UI text.
- [ ] **Animations**: Line masks slide up cleanly, Lenis smooth scrolling works on nav links (`scrollToSection`), and confidence fan bands animate left-to-right.
- [ ] **Accessibility & Fallbacks**: Reduced-motion media query (`prefers-reduced-motion: reduce`) disables continuous marquee animations and smooth scroll locks.
- [ ] **Dark Mode**: Theme toggles seamlessly and persists across reloads (`localStorage`).
