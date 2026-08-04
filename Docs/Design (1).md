# Design.md — currentvehicles.com

> Layout, design system, and tech stack reference. Content is excluded — this document covers structure, visual patterns, and implementation only.

---

## Tech Stack

### Frontend Framework
- **Gatsby 5.x** (React-based static site generator) — confirmed via `meta-generator`
- **React** — component-based UI
- **GraphQL** — Gatsby's data layer

### CMS
- **DatoCMS** — headless CMS; all media assets are served from `datocms-assets.com`

### Hosting / CDN
- Static site (likely **Netlify** or **Gatsby Cloud** / Vercel based on Gatsby + DatoCMS pairing)
- Assets served via DatoCMS's built-in CDN with image transforms (`?auto=format&w=744`)

### Analytics / Tag Management
- **Google Tag Manager** (`GTM-5DLPMX6`)

### Third-party Integrations
- **HelpScout Docs** — external help center
- **TripAdvisor** — reviews link-out
- **iubenda** — Privacy policy & cookie consent

### Possible / Recommended Additions
- **Stripe** or similar — payment processing for bookings
- **Mapbox / Google Maps** — charging point map
- **Framer Motion** — scroll animations (inferred from wiggle divider + section reveals)

---

## Visual Design System

### Color Palette

| Role | Value | Usage |
|---|---|---|
| Background (primary) | `#FFFFFF` | Page body |
| Background (dark section) | `~#0A0A0A` or deep navy | Footer wave area |
| Accent / Brand | `~#FF4F6E` coral-pink | Divider wiggle SVG, footer wave lines |
| Text (primary) | `~#111111` | Headings, body |
| Text (secondary) | `~#666666` | Supporting copy, specs |
| CTA Button | Pink/coral accent | "Book now" buttons |

> Pink/coral is the signature brand color, used exclusively as a decorative accent — not for large fills.

### Typography

- **Display / Hero headline** — large, bold sans-serif (likely a geometric or rounded sans e.g. *Circular*, *DM Sans*, or *Inter* at heavy weight)
- **Body** — clean, readable sans-serif; medium weight
- **UI labels / specs** — smaller, possibly monospaced or tabular figures for pricing
- **Type scale** — wide — hero H1 is very large; card headings (H3) are modest; body is compact

### Spacing & Layout

- Max-width container: ~`1200px` centered
- Section vertical padding: generous (`80px–120px`)
- Grid: CSS Grid or Flexbox for vehicle cards (3-column on desktop, 1-column on mobile)
- Card gap: ~`24px`

---

## Layout Sections (Top to Bottom)

### 1. Navigation Bar
```
[ Logo / Wordmark ]    [ Vehicles | Charging | Help ]    [ Book now CTA ]
```
- Sticky or fixed top bar
- Minimal — logo left, nav links center/right, single CTA button (pill/rounded style)
- No mega-menu; flat nav
- Mobile: hamburger or simplified

---

### 2. Hero Section
```
┌────────────────────────────────────────┐
│  Large H1 headline                     │
│  Short subheadline (1 line)            │
│                                        │
│  ┌──────────┐ ┌──────────┐            │
│  │ Pick up  │ │ Drop off │            │
│  └──────────┘ └──────────┘            │
│  [ Check availability ] (CTA button)  │
│                                        │
│  ─ Fine print disclaimer ─            │
│                                        │
│  [ Full-width hero image / vehicle ]  │
└────────────────────────────────────────┘
```
- Two date/time picker inputs side by side (inline booking widget)
- CTA button below pickers — prominent, accent color
- Fine print in small text beneath CTA
- Hero image spans full width below or behind the text block

---

### 3. Vehicle Fleet Grid
```
┌──────────────────────────────────────────────┐
│  Section heading (H2)                        │
│  Section subheading                          │
│                                              │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  │
│  │ [image]  │  │ [image]  │  │ [image]  │  │
│  │ Name     │  │ Name     │  │ Name     │  │
│  │ • spec   │  │ • spec   │  │ • spec   │  │
│  │ • spec   │  │ • spec   │  │ • spec   │  │
│  │ $price   │  │ $price   │  │ $price   │  │
│  │[Book now]│  │[Book now]│  │[Book now]│  │
│  └──────────┘  └──────────┘  └──────────┘  │
└──────────────────────────────────────────────┘
```
- 3-column card grid on desktop
- Each card: vehicle image (top, transparent/white BG), name, bullet-point specs list, pricing, CTA
- Cards use subtle shadow or border; no heavy visual weight
- Vehicle images served via DatoCMS transforms (`?auto=format&w=744`)

---

### 4. Feature / USP Row (3-column)
```
┌──────────────────────────────────────────────┐
│  ┌──────────────┐ ┌──────────────┐ ┌──────┐ │
│  │ Icon/emoji   │ │ Icon/emoji   │ │ ...  │ │
│  │ Heading      │ │ Heading      │ │      │ │
│  │ Description  │ │ Description  │ │      │ │
│  └──────────────┘ └──────────────┘ └──────┘ │
└──────────────────────────────────────────────┘
```
- Three equal-width columns
- Open layout — no card boxes — just icon + heading + short paragraph
- Icon-first vertical stack per column

---

### 5. Policy / Info Banner (2-column)
```
┌────────────────────────────────────────────┐
│  H2 heading                                │
│  Body paragraph + inline text link         │
│                               [ image ]    │
└────────────────────────────────────────────┘
```
- Two-column layout: text left, image right (decorative aside)
- Soft or white background section

---

### 6. Decorative Wiggle Divider
- Full-width SVG wavy line in pink/coral (`divider-wiggle-pink`)
- Visual break between content sections and dark-background section
- Purely decorative; `aria-hidden="true"`

---

### 7. "Getting Started" Steps Section (2-column)
```
┌────────────────────────────────────────────┐
│  [ Square photo — focal-point cropped ]    │
│                                            │
│  H2 heading          H3 subtitle           │
│                                            │
│  ① Step description                        │
│  ② Step description                        │
│  ③ Step description                        │
│                                            │
│  [ Book now ] CTA                          │
└────────────────────────────────────────────┘
```
- Photo left, steps list right (or stacked on mobile)
- Steps numbered 1–3 with plain text — no bullet icons
- Image uses `ar=1:1` square crop with `fp-x`/`fp-y` focal-point via DatoCMS

---

### 8. Testimonials Section
```
┌────────────────────────────────────────────────────────┐
│  H2 heading          [ More → ] (external link)        │
│                                                        │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │ "Quote"  │ │ "Quote"  │ │ "Quote"  │ │ "Quote"  │ │
│  │ Name     │ │ Name     │ │ Name     │ │ Name     │ │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │
└────────────────────────────────────────────────────────┘
```
- Horizontal scroll or multi-column grid of review cards
- Each card: quote text + reviewer name only (no avatar, no star rating)
- "More" link points to TripAdvisor listing

---

### 9. Footer Wave Decoration
- Two layered SVG wave images: `footer-line-pink-back` and `footer-line-pink-front`
- Creates a depth/parallax effect — back wave sits behind, front wave overlaps
- Dark background emerges beneath the waves
- Implemented via CSS `position: relative/absolute` stacking

---

### 10. Footer
```
┌────────────────────────────────────────────────┐
│  [ Logo ]                                      │
│                                                │
│  Vehicles | Charging | Help | Contact          │
│                                                │
│  [ Instagram SVG icon ]                        │
│                                                │
│  Terms | Privacy | Cookies                     │
│                                                │
│  Copyright line                                │
└────────────────────────────────────────────────┘
```
- Dark background (matches wave bottom)
- Two rows of links: primary nav + legal nav
- Single social icon (Instagram, SVG from DatoCMS)
- Minimal — no mega-footer

---

## Component Inventory

| Component | Notes |
|---|---|
| `<NavBar>` | Sticky, logo + links + CTA pill button |
| `<BookingWidget>` | Pick-up / drop-off date pickers + availability CTA |
| `<HeroImage>` | Full-width responsive image below fold |
| `<VehicleCard>` | Image, name, specs list, price, CTA button |
| `<VehicleGrid>` | 3-col CSS Grid of `VehicleCard` |
| `<FeatureItem>` | Icon + heading + description |
| `<FeatureRow>` | 3-col flex row of `FeatureItem` |
| `<PolicyBanner>` | 2-col text + image |
| `<WaveDivider>` | SVG decorative break, `aria-hidden` |
| `<StepsSection>` | Numbered list + square focal-point photo |
| `<TestimonialCard>` | Quote + reviewer name |
| `<TestimonialsRow>` | Scrollable/grid row of `TestimonialCard` |
| `<FooterWaves>` | Layered SVG back + front waves |
| `<Footer>` | Links, social icon, legal, copyright |

---

## Responsive Behavior

| Breakpoint | Layout Change |
|---|---|
| Desktop (`≥1024px`) | 3-col vehicle grid, 2-col steps section, side-by-side booking inputs |
| Tablet (`768–1023px`) | 2-col vehicle grid, stacked steps section |
| Mobile (`<768px`) | 1-col everything, hamburger nav, booking widget stacks vertically |

- `user-scalable=no` in viewport meta — intentional fixed-scale mobile experience (common for booking UIs)

---

## Image Strategy

- All images served from **DatoCMS CDN** with URL-based transforms
- Format: `?auto=format` (WebP when browser supports it)
- Width: `?w=744` for cards, `?w=1200` for hero/full-width
- Aspect ratio crop: `?ar=1:1&fit=crop&crop=focalpoint` for square crops
- Likely uses `gatsby-plugin-image` for lazy loading + blur-up placeholder

---

## Accessibility Notes

- Decorative images should use `aria-hidden="true"` or empty `alt=""`
- Vehicle images use descriptive `alt` text (vehicle name)
- `user-scalable=no` in viewport is an a11y concern — flagged for review
- Focus management needed for date picker inputs in booking widget
- Ensure CTA buttons have sufficient color contrast against accent background
