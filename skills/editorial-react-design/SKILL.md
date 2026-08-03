---
name: editorial-react-design
description: Complete engineering skill for designing and building bespoke, editorial-grade React web applications and market intelligence platforms. Implements Fraunces serif headlines, IBM Plex Sans body, IBM Plex Mono tabular data, Framer Motion line masks, Lenis momentum scrolling, custom SVG confidence fan charts, Tailwind CSS design tokens, and dark mode state management. Enforces strict anti-slop filters, plain active copy rules, and direct APK sideload patterns. Activate this skill when asked for editorial web designs, price forecasting dashboards, high-aesthetic landing pages, or bespoke React applications avoiding generic AI templates.
---

# Editorial React Web Application Skill

This skill provides an authoritative, step-by-step framework for designing and building bespoke, editorial-grade React web applications. It codifies the anti-slop filters, design tokens, typography rules, signature SVG visualizations, and component patterns extracted from the production CroFu prompt.

---

## 1. Core Intent & Single Job Rule

Every editorial web application must be designed around **what the product actually does**, not a vague "AI-powered app" premise.
- **Single Job**: Make someone trust a specific primary output (e.g., a forecasted price point with confidence bounds) enough to act on it.
- **Audience Focus**: Tailor primary CTAs and typography to domain actors (e.g., farmers, agricultural traders, supply chain managers, or developers).

---

## 2. Anti-Slop Filter & Design Principles

Before writing any layout or component code, enforce these strict anti-patterns:

### ❌ Anti-Slop Defaults to Avoid
1. **Generic AI-Slop Clusters**:
   - *Cluster 1*: Warm cream + high-contrast serif + terracotta/clay accent (`#D97757`).
   - *Cluster 2*: Near-black + single bright acid-green or vermilion.
   - *Cluster 3*: Broadsheet hairline rules + zero border-radius + dense newspaper columns.
2. **Generic Components**: Inter or Poppins as the only typeface, purple-to-blue gradients, glassmorphism/frosted-glass cards, pill-buttons on everything.
3. **Fake Decorators**: Decorative `01 / 02 / 03` numbering where content isn't a sequence, generic stock photos of "farmers with tablets", fake Google Play / App Store badges for direct APK sideloads.
4. **Fluff Marketing Verbiage**: Never use "revolutionize," "empower," "cutting-edge," "seamless," or "AI-driven insights." Use plain verbs in sentence case (e.g., "Check tomorrow's tomato price").

---

## 3. Design System Specification

### Typography Triad (Google Fonts)
- **Headline / Brand**: *Fraunces* (500/600) — Organic ink-trap serif. Numbers feel earned, not generated.
- **Body / Labels**: *IBM Plex Sans* (400/500) — Clean, legible UI typography.
- **Data / Metrics**: *IBM Plex Mono* (400/500) — Tabular figures (`tabular-nums`) for prices, dates, ranges, and metrics.

### Color Palette Tokens (`src/index.css`)
```css
:root {
  --bg: #F6F2E7;          /* Warm Editorial Cream */
  --surface: #FFFFFF;     /* Clean Surface White */
  --ink: #1C231E;         /* Deep Charcoal Ink */
  --ink-2: #5C6659;       /* Muted Sage-Ink */
  --border: #E3DDCB;      /* Subtle Warm Border */
  --brand: #204A38;       /* Deep Forest Green */
  --sage: #7C9C7F;        /* Soft Sage Green */
  --gold: #B8872E;        /* Warm Gold (Loudest Color) */
  --positive: #4C7A52;    /* Muted Positive Green */
  --negative: #B85C42;    /* Terracotta Negative */
}

.dark {
  --bg: #0F1613;          /* Dark Emerald Black */
  --surface: #171F1A;     /* Dark Surface Green-Black */
  --ink: #ECE7D9;         /* Soft Cream Ink */
  --ink-2: #93A090;       /* Muted Olive Ink */
  --border: #2A342D;      /* Dark Border */
  --brand: #3E8B63;       /* Vibrant Emerald Brand */
  --sage: #8FB08F;        /* Pale Sage */
  --gold: #E0AC4C;        /* Bright Gold Accent */
}
```

> **The Gold Budget Rule**: Gold is the loudest color in the system. Spend it on **one thing per screen** (the core forecast number). Do not let it leak into decorative borders or background pills.

---

## 4. The Signature Risk: Animated Confidence Fan Chart

The hero element is not a text tagline over a gradient — it is a **live-feeling forecast chart**.

### Key Signature Requirements
1. **Observed vs. Forecast Split**: Draw a solid line for historical data ($t-30$ to $t$) and a dashed trajectory line into the future ($t+1$ to $t+14$).
2. **Visible Confidence Band**: Render a shaded region between lower and upper bounds fanning out as it moves into the future to communicate uncertainty honestly.
3. **Transition Marker**: Label the exact vertical line where observed data transitions into forecast.
4. **Framer Motion Reveal**: Animate the clip-path width from left to right for the line draw and confidence fan expansion.

- Refer to [references/svg_chart_architecture.md](references/svg_chart_architecture.md) for full coordinate formulas and polygon path algorithms.

---

## 5. Content Architecture & Section Blueprints

| Section | Component Pattern | Specific Design Rules |
| :--- | :--- | :--- |
| **Hero** | `Hero` + `ForecastChart` | One real number in Fraunces (e.g. `₹2,475.50`), a real sentence headline, primary CTA ("Check tomorrow's prices"), quiet secondary APK button. |
| **Coverage** | `Coverage` | Interactive 4-crop × 2-market selector grid with active gold/brand borders. |
| **Method** | `Pipeline` | Genuine 4-step sequence (Ingest → Engineer → Route → Bound). Horizontal process line; numbering earned here. |
| **Accuracy** | `Accuracy` | Out-of-sample validation table (MAPE, RMSE, MAE) styled like an engineering changelog. |
| **Developers** | `DevAPI` | REST API endpoints (`/predict/{region}/{vegetable}`) shown as monospaced request/response JSON pairs. |
| **Android App** | `GetApp` | Direct APK sideload CTA. Displays version/file size specs (`v0.1.0 · ~12 MB`). Includes plain notice for unknown sources. |
| **Final CTA** | `FinalCTA` | Single clear next step matched to target users. |

---

## 6. Sideload APK & Copy Voice Rules

### Direct APK Sideload CTA Guidelines
- **No Fake Store Badges**: Never use fake Google Play or App Store graphics for direct APK downloads.
- **Specifics on Button**: Include version, size, and platform (`Download APK · v0.1.0 · ~12 MB · Android 8+`).
- **Plain Notice**: State plainly near the button: *"You'll need to allow installs from unknown sources in your device settings."*
- **Secondary Styling**: Keep APK button as an outline or ink-colored secondary action.

### Active Verb Copy Rules
- Use plain verbs, sentence case, active voice.
- Name things by what the user controls: *"Check tomorrow's tomato price"* rather than *"Leverage AI-driven insights."*
- Always use exact units ($₹/\text{Quintal}$, day counts, $\%$, MAPE).

---

## 7. Progressive Disclosure References

For code blueprints and mathematical formulas, inspect:
- [references/animation_patterns.md](references/animation_patterns.md) — Blueprints for `LineMask`, `useLenis`, `scrollToSection`, and viewport `Reveal`.
- [references/svg_chart_architecture.md](references/svg_chart_architecture.md) — Mathematical formulas for SVG coordinate transformation and confidence polygon paths.

---

## 8. Quality & Execution Bar Checklist

Before delivering an editorial React web application, verify:
- [ ] **Compilation**: `npm run build` exits with code 0 without PostCSS or ES module errors.
- [ ] **Anti-Slop Audit**: Zero generic purple/blue gradients, zero glassmorphism, zero fake store badges, no fluff words.
- [ ] **Gold Budget**: Gold accent (`--gold`) is spent only on the primary forecast number per view.
- [ ] **Typography**: Headlines in *Fraunces*, body in *IBM Plex Sans*, prices/dates in *IBM Plex Mono* (`tabular-nums`).
- [ ] **Focus & Accessibility**: Visible keyboard focus states (`:focus-visible`) and `prefers-reduced-motion` support.
- [ ] **Dark Mode**: Theme toggles seamlessly and persists across reloads (`localStorage`).
