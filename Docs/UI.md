# CroFu — Color & Typography System

*Crop price prediction app — light & dark modes*

---

## 1. Design principles

- **Agricultural, not fintech-generic.** Green and gold come from the mark itself — deep forest for structure, harvest gold for anything meaning "price" or "value."
- **Quiet authority.** Warm paper and near-black-green instead of pure white/black. Restrained, editorial, not neon-SaaS.
- **Trend colors that aren't stock-ticker red/green.** Moss for gains, terracotta for losses — reads as harvest, not trading floor.

---

## 2. Light mode

| Token | Hex | Role |
|---|---|---|
| `bg` | `#F6F2E7` | App background — warm paper |
| `surface` | `#FFFFFF` | Cards, sheets, elevated panels |
| `ink` | `#1C231E` | Primary text |
| `ink-secondary` | `#5C6659` | Secondary/muted text |
| `border` | `#E3DDCB` | Hairlines, dividers |
| `brand` | `#204A38` | Primary buttons, active states, logo green |
| `sage` | `#7C9C7F` | Secondary accents, icons, chips |
| `gold` | `#B8872E` | Price/value emphasis — used sparingly |
| `positive` | `#4C7A52` | Price up / gains |
| `negative` | `#B85C42` | Price down / losses |

## 3. Dark mode

| Token | Hex | Role |
|---|---|---|
| `bg` | `#0F1613` | App background — near-black, green undertone |
| `surface` | `#171F1A` | Cards, sheets, elevated panels |
| `ink` | `#ECE7D9` | Primary text — warm off-white, ties back to light mode's paper |
| `ink-secondary` | `#93A090` | Secondary/muted text |
| `border` | `#2A342D` | Hairlines, dividers |
| `brand` | `#3E8B63` | Primary buttons, active states — brightened for dark contrast |
| `sage` | `#8FB08F` | Secondary accents, icons, chips |
| `gold` | `#E0AC4C` | Price/value emphasis — used sparingly |
| `positive` | `#5FA26A` | Price up / gains |
| `negative` | `#D97B5C` | Price down / losses |

**Usage rule:** gold is the loudest color in the system — reserve it for the single most important number on a screen (predicted price, key stat). Everything else stays brand green, sage, or neutral ink.

---

## 4. Typography

| Role | Font | Weight | Notes |
|---|---|---|---|
| Headlines, hero numbers, brand name | **Fraunces** | 500 / 600 | Organic ink-trap serif — editorial, trustworthy, avoids the generic-AI look |
| Body, labels, navigation, UI copy | **IBM Plex Sans** | 400 / 500 | Clean and technical, more character than Inter/Poppins |
| Prices, percentages, timestamps, any tabular data | **IBM Plex Mono** | 400 / 500 | Tabular figures — numbers align in columns across forecast rows |

All three are free via Google Fonts:

```css
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=IBM+Plex+Sans:wght@400;500&family=IBM+Plex+Mono:wght@400;500&display=swap');

--font-headline: 'Fraunces', serif;
--font-body: 'IBM Plex Sans', sans-serif;
--font-mono: 'IBM Plex Mono', monospace;
```

### Type scale (suggested)

| Use | Font | Size | Weight |
|---|---|---|---|
| App / hero title | Fraunces | 30–36px | 600 |
| Section headline | Fraunces | 22–26px | 600 |
| Card price (hero number) | Fraunces | 24–28px | 600 |
| Body text | IBM Plex Sans | 15–16px | 400 |
| Labels, captions | IBM Plex Sans | 12–13px | 500 |
| Price/percentage/data | IBM Plex Mono | 14–18px | 400 / 500 |

---

## 5. What to avoid

- Purple-to-blue gradients
- Glassmorphism / frosted-glass cards
- Neon "AI green" (`#10B981`-style emerald)
- Pill-shaped buttons everywhere
- Inter or Poppins as the sole typeface
- Pure black `#000000` / pure white `#FFFFFF` as primary surfaces

---

## 6. CSS variables (drop-in)

```css
:root {
  --bg: #F6F2E7;
  --surface: #FFFFFF;
  --ink: #1C231E;
  --ink-secondary: #5C6659;
  --border: #E3DDCB;
  --brand: #204A38;
  --sage: #7C9C7F;
  --gold: #B8872E;
  --positive: #4C7A52;
  --negative: #B85C42;
}

[data-theme="dark"] {
  --bg: #0F1613;
  --surface: #171F1A;
  --ink: #ECE7D9;
  --ink-secondary: #93A090;
  --border: #2A342D;
  --brand: #3E8B63;
  --sage: #8FB08F;
  --gold: #E0AC4C;
  --positive: #5FA26A;
  --negative: #D97B5C;
}
```
