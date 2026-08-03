# Editorial React Animation Patterns

This reference details the core Framer Motion animation patterns used in editorial-grade web applications.

## 1. Line-Mask Text Reveals (`LineMask`)
Line masking creates a refined, publication-grade text reveal effect where text lines slide upward out of an overflow-hidden container.

```jsx
import { motion } from "framer-motion";

export function LineMask({ children, delay = 0 }) {
  return (
    <span className="inline-block overflow-hidden pb-[0.15em] -mb-[0.15em]">
      <motion.span
        className="inline-block will-change-transform"
        initial={{ y: "110%" }}
        animate={{ y: "0%" }}
        transition={{
          duration: 1.1,
          ease: [0.7, 0, 0.15, 1], // Custom editorial cubic-bezier
          delay,
        }}
      >
        {children}
      </motion.span>
    </span>
  );
}
```

## 2. Lenis Inertia Momentum Scroll Hook (`useLenis`)
Integrates Lenis for smooth momentum scrolling while adhering to user preferences for reduced motion.

```javascript
import { useEffect } from "react";
import Lenis from "lenis";

export function useLenis() {
  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) return;

    const lenis = new Lenis({
      duration: 1.15,
      easing: (t) => 1 - Math.pow(1 - t, 3),
      smoothWheel: true,
      wheelMultiplier: 1,
      touchMultiplier: 1.2,
    });

    window.lenis = lenis;

    let raf;
    function loop(time) {
      lenis.raf(time);
      raf = requestAnimationFrame(loop);
    }
    raf = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(raf);
      lenis.destroy();
      window.lenis = null;
    };
  }, []);
}

export function scrollToSection(e, targetId) {
  if (e && e.preventDefault) e.preventDefault();
  const targetEl = document.querySelector(targetId);
  if (!targetEl) return;

  if (window.lenis) {
    window.lenis.scrollTo(targetEl, { offset: -20, duration: 1.2 });
  } else {
    targetEl.scrollIntoView({ behavior: "smooth" });
  }
}
```

## 3. Viewport Scroll Reveal (`Reveal`)
Subtle fade-in and slide-up animation triggered when elements scroll into the viewport.

```jsx
import React, { useRef } from "react";
import { motion, useInView } from "framer-motion";

export function Reveal({ children, delay = 0, y = 24, className = "" }) {
  const ref = useRef(null);
  const inView = useInView(ref, { once: true, margin: "-80px" });

  return (
    <motion.div
      ref={ref}
      initial={{ opacity: 0, y }}
      animate={inView ? { opacity: 1, y: 0 } : {}}
      transition={{ duration: 0.9, ease: [0.7, 0, 0.15, 1], delay }}
      className={className}
    >
      {children}
    </motion.div>
  );
}
```
