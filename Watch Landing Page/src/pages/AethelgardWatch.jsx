import React, { useEffect, useState, useRef } from "react";
import { motion, useScroll, useTransform, useInView } from "framer-motion";
import DeviationChart from "@/components/watch/DeviationChart";
import { CALIBRES, ISO_AUDIT_LOG } from "@/lib/horologyData";
import { useLenis, useTheme, toggleTheme, scrollToSection } from "@/lib/watchHooks";

/* ---------- Reveal wrapper ---------- */
function Reveal({ children, delay = 0, y = 24, className = "" }) {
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

/* ---------- Masked line reveal for hero headline ---------- */
function LineMask({ children, delay = 0 }) {
  return (
    <span className="line-mask">
      <motion.span
        className="line-inner"
        initial={{ y: "110%" }}
        animate={{ y: "0%" }}
        transition={{
          duration: 1.1,
          ease: [0.7, 0, 0.15, 1],
          delay,
        }}
      >
        {children}
      </motion.span>
    </span>
  );
}

/* ---------- Nav ---------- */
function Nav({ onToggle, isDark }) {
  return (
    <header
      className="fixed top-0 inset-x-0 z-40"
      style={{
        background: "linear-gradient(to bottom, var(--bg) 60%, transparent)",
      }}
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-10 py-5 flex items-center justify-between">
        <a
          href="#top"
          onClick={(e) => scrollToSection(e, "#top")}
          className="font-serif text-[22px] tracking-tight"
          style={{ color: "var(--ink)", fontWeight: 600 }}
          data-testid="brand-logo"
        >
          Aethelgard<span style={{ color: "var(--gold)" }}>.</span>
        </a>
        <nav className="hidden md:flex items-center gap-8 text-sm">
          <a href="#calibre" onClick={(e) => scrollToSection(e, "#calibre")} className="linky" data-testid="nav-calibre">
            Calibres
          </a>
          <a href="#telemetry" onClick={(e) => scrollToSection(e, "#telemetry")} className="linky" data-testid="nav-telemetry">
            Telemetry
          </a>
          <a href="#audit" onClick={(e) => scrollToSection(e, "#audit")} className="linky" data-testid="nav-audit">
            COSC Audit
          </a>
          <a href="#specifications" onClick={(e) => scrollToSection(e, "#specifications")} className="linky" data-testid="nav-specs">
            Specifications
          </a>
          <a href="#manual" onClick={(e) => scrollToSection(e, "#manual")} className="linky" data-testid="nav-manual">
            Manual & PDF
          </a>
        </nav>
        <button
          onClick={onToggle}
          className="text-[11px] font-mono tracking-[0.14em] uppercase px-3 py-2 border"
          style={{ borderColor: "var(--border)" }}
          data-testid="theme-toggle"
          aria-label="Toggle color mode"
        >
          {isDark ? "◐ Light" : "◑ Dark"}
        </button>
      </div>
    </header>
  );
}

/* ---------- Editorial Marquee ---------- */
function EditorialMarquee() {
  const items = [
    "CALIBRE 9021",
    "CONSTANT-FORCE ESCAPEMENT",
    "28,800 VPH (4 HZ)",
    "SILICON BALANCE SPRING",
    "72-HOUR POWER RESERVE",
    "-0.2S / +0.4S DAILY VARIANCE",
    "COSC & ISO 3159 CERTIFIED",
    "GRADE 5 TITANIUM CAGE",
  ];
  const row = [...items, ...items];
  return (
    <div
      className="py-8 border-y overflow-hidden"
      style={{ borderColor: "var(--border)" }}
    >
      <div className="marquee-track">
        {row.map((t, i) => (
          <span
            key={i}
            className="font-serif text-[42px] md:text-[64px] leading-none px-8 whitespace-nowrap"
            style={{
              color: i % 2 === 0 ? "var(--ink)" : "var(--ink-2)",
              fontStyle: i % 3 === 0 ? "italic" : "normal",
              fontWeight: 500,
            }}
          >
            {t}{" "}
            <span style={{ color: "var(--gold)", margin: "0 0.4em" }}>·</span>
          </span>
        ))}
      </div>
    </div>
  );
}

/* ---------- Hero ---------- */
function Hero() {
  const ref = useRef(null);
  const { scrollYProgress } = useScroll({
    target: ref,
    offset: ["start start", "end start"],
  });
  const blob1Y = useTransform(scrollYProgress, [0, 1], [0, -120]);
  const blob2Y = useTransform(scrollYProgress, [0, 1], [0, 80]);
  const chartY = useTransform(scrollYProgress, [0, 1], [0, -40]);

  return (
    <section
      ref={ref}
      id="top"
      className="relative overflow-hidden pt-32 md:pt-40 pb-16 md:pb-24 grain"
    >
      {/* Parallax blobs */}
      <motion.div style={{ y: blob1Y }} className="parallax-blob" aria-hidden>
        <div
          className="absolute -top-10 -right-10 w-[480px] h-[480px] rounded-full"
          style={{
            background: "radial-gradient(closest-side, var(--sage), transparent 70%)",
            opacity: 0.25,
          }}
        />
      </motion.div>
      <motion.div style={{ y: blob2Y }} className="parallax-blob" aria-hidden>
        <div
          className="absolute top-[40%] -left-40 w-[520px] h-[520px] rounded-full"
          style={{
            background: "radial-gradient(closest-side, var(--gold), transparent 70%)",
            opacity: 0.15,
          }}
        />
      </motion.div>

      <div className="max-w-[1400px] mx-auto px-6 md:px-10 relative">
        {/* Meta row */}
        <div
          className="flex items-center justify-between mb-10 font-mono text-[10.5px] tabular tracking-[0.14em] uppercase"
          style={{ color: "var(--ink-2)" }}
        >
          <motion.span
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.3, duration: 0.8 }}
          >
            <span style={{ color: "var(--positive)" }}>●</span> Horological Telemetry · Live Audit
          </motion.span>
          <motion.span
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.35, duration: 0.8 }}
          >
            Issue 09 · Geneva Laboratory
          </motion.span>
        </div>

        {/* Two-column layout: metric & headline on left, chart on right */}
        <div className="grid md:grid-cols-12 gap-8 md:gap-12 items-end">
          <div className="md:col-span-5">
            <div
              className="font-mono text-[11px] tabular tracking-[0.16em] uppercase mb-4"
              style={{ color: "var(--ink-2)" }}
            >
              Calibre 9021 · Daily Rate Deviation
            </div>

            <div className="mb-6">
              {/* Loudest Accent: Spent exclusively on the core metric */}
              <div
                className="font-serif tabular leading-[0.9] mb-3"
                style={{
                  fontWeight: 600,
                  fontSize: "clamp(54px, 7.5vw, 112px)",
                  color: "var(--gold)",
                  letterSpacing: "-0.02em",
                }}
                data-testid="hero-metric-number"
              >
                <motion.span
                  initial={{ opacity: 0, y: 40 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{
                    duration: 1.2,
                    delay: 0.6,
                    ease: [0.7, 0, 0.15, 1],
                  }}
                  className="inline-block"
                >
                  -0.2s / +0.4s
                </motion.span>
              </div>
              <div
                className="font-mono text-xs tabular tracking-[0.1em] uppercase"
                style={{ color: "var(--ink-2)" }}
              >
                Seconds per Day &nbsp;·&nbsp; ISO 3159 14-Day Certified
              </div>
            </div>

            <h1
              className="font-serif text-[clamp(28px,3.2vw,42px)] leading-[1.08] mb-8"
              style={{
                fontWeight: 500,
                letterSpacing: "-0.015em",
                color: "var(--ink)",
              }}
            >
              <LineMask delay={0.35}>
                Engineered to maintain an
              </LineMask>{" "}
              <LineMask delay={0.45}>
                <em style={{ fontStyle: "italic", color: "var(--brand)" }}>
                  oscillatory rate variance
                </em>
              </LineMask>{" "}
              <LineMask delay={0.55}>
                of less than half a second daily —
              </LineMask>{" "}
              <LineMask delay={0.65}>
                <span style={{ color: "var(--ink-2)" }}>
                  validated across 6 position angles and
                </span>
              </LineMask>{" "}
              <LineMask delay={0.75}>
                <span style={{ color: "var(--ink-2)" }}>
                  3 temperature boundaries.
                </span>
              </LineMask>
            </h1>

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 1.4, duration: 0.7 }}
              className="flex flex-wrap items-center gap-4"
            >
              <a
                href="#audit"
                onClick={(e) => scrollToSection(e, "#audit")}
                className="btn-primary"
                data-testid="cta-primary"
              >
                Inspect ISO Audit Data
                <svg width="16" height="12" viewBox="0 0 16 12" fill="none">
                  <path d="M1 6h13m0 0L9 1m5 5L9 11" stroke="currentColor" strokeWidth="1.5" />
                </svg>
              </a>
              <a
                href="#manual"
                onClick={(e) => scrollToSection(e, "#manual")}
                className="text-sm linky"
                style={{ color: "var(--ink-2)" }}
                data-testid="cta-secondary"
              >
                or download Technical Specification PDF
              </a>
            </motion.div>
          </div>

          <motion.div className="md:col-span-7" style={{ y: chartY }}>
            <div
              className="p-4 md:p-6 border relative"
              style={{
                background: "var(--surface)",
                borderColor: "var(--border)",
              }}
            >
              <div
                className="flex items-center justify-between mb-3 font-mono text-[10.5px] tabular tracking-[0.14em] uppercase"
                style={{ color: "var(--ink-2)" }}
              >
                <span>Fig. 01 &nbsp;·&nbsp; Isochronism Drift Telemetry</span>
                <span>
                  Escapement: <span style={{ color: "var(--ink)" }}>Constant-Force</span>
                </span>
              </div>
              <DeviationChart />
            </div>
          </motion.div>
        </div>
      </div>
    </section>
  );
}

/* ---------- Calibres Grid ---------- */
function CalibresGrid() {
  const [selectedKey, setSelectedKey] = useState("c9021");
  const selected = CALIBRES.find((c) => c.key === selectedKey);

  return (
    <section
      id="calibre"
      className="py-24 md:py-32 border-t"
      style={{ borderColor: "var(--border)" }}
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-10">
        <Reveal>
          <div className="grid md:grid-cols-12 gap-8 mb-14 items-end">
            <div className="md:col-span-5">
              <div
                className="font-mono text-[11px] tabular tracking-[0.16em] uppercase mb-4"
                style={{ color: "var(--gold)" }}
              >
                Ch. 01 &nbsp;/&nbsp; Movements
              </div>
              <h2
                className="font-serif text-[clamp(36px,5vw,68px)] leading-[0.98]"
                style={{ fontWeight: 500, letterSpacing: "-0.02em" }}
              >
                Four movements.<br />
                <em style={{ color: "var(--brand)" }}>Zero compromise.</em>
              </h2>
            </div>
            <div className="md:col-span-6 md:col-start-7">
              <p
                className="text-base md:text-lg leading-relaxed"
                style={{ color: "var(--ink-2)" }}
              >
                Select a movement architecture. Every calibre is regulated in
                six positions over a 14-day observation window in Geneva.
              </p>
            </div>
          </div>
        </Reveal>

        {/* Calibre Grid */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 md:gap-4">
          {CALIBRES.map((c, i) => {
            const active = selectedKey === c.key;
            return (
              <Reveal key={c.key} delay={0.1 + i * 0.08}>
                <button
                  onClick={() => setSelectedKey(c.key)}
                  data-testid={`calibre-${c.key}`}
                  className="group text-left w-full block border transition-colors"
                  style={{
                    borderColor: active ? "var(--ink)" : "var(--border)",
                    background: active ? "var(--ink)" : "var(--surface)",
                    color: active ? "var(--bg)" : "var(--ink)",
                  }}
                >
                  <div
                    className="relative overflow-hidden aspect-[4/5]"
                    style={{ background: "var(--bg)" }}
                  >
                    <img
                      src={c.img}
                      alt={c.label}
                      loading="lazy"
                      className="absolute inset-0 w-full h-full object-cover transition-transform duration-[1200ms]"
                      style={{
                        filter: "grayscale(0.25) contrast(1.05)",
                        transform: active ? "scale(1.06)" : "scale(1)",
                      }}
                    />
                    <div
                      className="absolute inset-0"
                      style={{
                        background:
                          "radial-gradient(60% 50% at 30% 30%, transparent 0%, rgba(10,15,13,0.55) 100%)",
                      }}
                    />
                    <div className="absolute top-3 left-3 font-mono text-[10px] tabular tracking-[0.14em] uppercase text-white opacity-80">
                      {c.index}
                    </div>
                  </div>
                  <div className="p-4 md:p-5">
                    <div className="flex items-baseline justify-between mb-2">
                      <div
                        className="font-serif text-xl md:text-2xl"
                        style={{ fontWeight: 500, letterSpacing: "-0.01em" }}
                      >
                        {c.label}
                      </div>
                    </div>
                    <div
                      className="font-mono text-[11px] tabular opacity-75 mb-3"
                    >
                      {c.type}
                    </div>
                    <div className="font-mono text-xs tabular flex items-baseline justify-between border-t pt-3" style={{ borderColor: active ? "rgba(255,255,255,0.15)" : "var(--border)" }}>
                      <span className="opacity-70">Variance</span>
                      <span style={{ color: active ? "var(--gold)" : "var(--brand)", fontWeight: 600 }}>
                        {c.variance}
                      </span>
                    </div>
                  </div>
                </button>
              </Reveal>
            );
          })}
        </div>

        {/* Selected Calibre Specs Banner */}
        <Reveal delay={0.3}>
          <div
            className="mt-10 p-6 md:p-8 border flex flex-wrap items-baseline justify-between gap-6"
            style={{
              borderColor: "var(--border)",
              background: "var(--surface)",
            }}
          >
            <div>
              <div
                className="font-mono text-[10.5px] tabular tracking-[0.14em] uppercase mb-2"
                style={{ color: "var(--ink-2)" }}
              >
                Selected Specification · {selected.label}
              </div>
              <div
                className="font-serif tabular"
                style={{
                  fontWeight: 600,
                  fontSize: "clamp(36px, 4.5vw, 56px)",
                  color: "var(--gold)",
                  letterSpacing: "-0.02em",
                  lineHeight: 1,
                }}
              >
                {selected.variance}
                <span
                  className="font-mono ml-3"
                  style={{
                    color: "var(--ink-2)",
                    fontSize: "0.28em",
                    letterSpacing: "0.08em",
                  }}
                >
                  DAILY VARIANCE · ISO 3159
                </span>
              </div>
            </div>
            <div
              className="font-mono text-sm tabular flex flex-col gap-1"
              style={{ color: "var(--ink-2)" }}
            >
              <div>
                Frequency: <span style={{ color: "var(--ink)" }}>{selected.frequency}</span>
              </div>
              <div>
                Power Reserve: <span style={{ color: "var(--ink)" }}>{selected.powerReserve}</span>
              </div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

/* ---------- Horological Pipeline ---------- */
function Pipeline() {
  const steps = [
    {
      n: "01",
      title: "Lapping",
      body: "Escapement pallets polished to 0.1 micron flatness using diamond paste on solid tin laps.",
      tag: "Escapement",
    },
    {
      n: "02",
      title: "Poising",
      body: "Dynamic micro-weighting of the inertia rim to eliminate positional mass imbalances.",
      tag: "Balance",
    },
    {
      n: "03",
      title: "Tuning",
      body: "6-position thermal regulation across temperature thresholds from 8°C to 38°C.",
      tag: "Isochronism",
    },
    {
      n: "04",
      title: "Auditing",
      body: "Continuous 14-day optical rate logging against atomic clock standard.",
      tag: "Validation",
    },
  ];
  return (
    <section
      id="telemetry"
      className="py-24 md:py-32 border-t"
      style={{ borderColor: "var(--border)" }}
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-10">
        <Reveal>
          <div className="mb-16 md:mb-20 grid md:grid-cols-12 gap-8 items-end">
            <div className="md:col-span-6">
              <div
                className="font-mono text-[11px] tabular tracking-[0.16em] uppercase mb-4"
                style={{ color: "var(--gold)" }}
              >
                Ch. 02 &nbsp;/&nbsp; Process
              </div>
              <h2
                className="font-serif text-[clamp(36px,5vw,68px)] leading-[0.98]"
                style={{ fontWeight: 500, letterSpacing: "-0.02em" }}
              >
                How chronometric<br />
                <em style={{ color: "var(--brand)" }}>precision is earned.</em>
              </h2>
            </div>
            <div className="md:col-span-5 md:col-start-8">
              <p
                className="text-base md:text-lg leading-relaxed"
                style={{ color: "var(--ink-2)" }}
              >
                Precision is not a marketing claim. Four distinct stages of
                horological regulation, each logged and certified.
              </p>
            </div>
          </div>
        </Reveal>

        <div className="relative">
          <div
            className="hidden md:block absolute top-[36px] left-0 right-0 h-px"
            style={{ background: "var(--border)" }}
          />
          <div className="grid md:grid-cols-4 gap-8 md:gap-6">
            {steps.map((s, i) => (
              <Reveal key={s.n} delay={0.1 + i * 0.12}>
                <div className="relative">
                  <div className="hidden md:flex items-center justify-center absolute -top-[6px] left-0 w-3 h-3">
                    <span
                      className="w-3 h-3"
                      style={{
                        background: "var(--brand)",
                        borderRadius: "50%",
                      }}
                    />
                  </div>
                  <div
                    className="font-mono text-[11px] tabular tracking-[0.16em] uppercase pt-4 md:pt-10 mb-3"
                    style={{ color: "var(--ink-2)" }}
                  >
                    {s.n} &nbsp;·&nbsp; {s.tag}
                  </div>
                  <h3
                    className="font-serif text-3xl md:text-4xl mb-4"
                    style={{ fontWeight: 500, letterSpacing: "-0.015em" }}
                  >
                    {s.title}
                  </h3>
                  <p
                    className="text-sm md:text-[15px] leading-relaxed"
                    style={{ color: "var(--ink-2)" }}
                  >
                    {s.body}
                  </p>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

/* ---------- COSC Audit Table ---------- */
function AuditTable() {
  return (
    <section
      id="audit"
      className="py-24 md:py-32 border-t"
      style={{ borderColor: "var(--border)" }}
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-10">
        <Reveal>
          <div className="mb-14 md:mb-20 grid md:grid-cols-12 gap-8">
            <div className="md:col-span-6">
              <div
                className="font-mono text-[11px] tabular tracking-[0.16em] uppercase mb-4"
                style={{ color: "var(--gold)" }}
              >
                Ch. 03 &nbsp;/&nbsp; Verification
              </div>
              <h2
                className="font-serif text-[clamp(36px,5vw,68px)] leading-[0.98]"
                style={{ fontWeight: 500, letterSpacing: "-0.02em" }}
              >
                Logged like<br />
                <em style={{ color: "var(--brand)" }}>a telemetry record,</em>{" "}
                not a<br />claim.
              </h2>
            </div>
            <div className="md:col-span-5 md:col-start-8 self-end">
              <p
                className="text-base md:text-lg leading-relaxed"
                style={{ color: "var(--ink-2)" }}
              >
                Every watch is subjected to COSC + ISO 3159 14-day optical rate
                auditing. Positional angle, temperature, amplitude, and rate
                deviation are logged below.
              </p>
            </div>
          </div>
        </Reveal>

        <div className="border" style={{ borderColor: "var(--border)" }}>
          <div
            className="grid grid-cols-12 gap-4 px-6 py-4 font-mono text-[10.5px] tabular tracking-[0.14em] uppercase border-b"
            style={{
              borderColor: "var(--border)",
              color: "var(--ink-2)",
            }}
          >
            <div className="col-span-2">Date</div>
            <div className="col-span-3">Position Angle</div>
            <div className="col-span-2">Temp</div>
            <div className="col-span-2 text-right">Rate Variance</div>
            <div className="col-span-2 text-right">Amplitude</div>
            <div className="col-span-1 text-right">Status</div>
          </div>
          {ISO_AUDIT_LOG.map((row, i) => (
            <Reveal key={i} delay={0.05 * i}>
              <div
                className="grid grid-cols-12 gap-4 px-6 py-5 items-baseline border-b last:border-b-0 font-mono text-sm tabular"
                style={{ borderColor: "var(--border)" }}
              >
                <div className="col-span-2" style={{ color: "var(--ink-2)" }}>
                  {row.date}
                </div>
                <div className="col-span-3 font-serif text-lg" style={{ fontWeight: 500 }}>
                  {row.angle}
                </div>
                <div className="col-span-2" style={{ color: "var(--ink-2)" }}>
                  {row.temp}
                </div>
                <div
                  className="col-span-2 text-right font-mono"
                  style={{ color: "var(--positive)", fontWeight: 600 }}
                >
                  {row.rate}
                </div>
                <div className="col-span-2 text-right" style={{ color: "var(--ink-2)" }}>
                  {row.amp}
                </div>
                <div
                  className="col-span-1 text-right text-[10.5px] tracking-[0.12em] uppercase"
                  style={{ color: "var(--brand)" }}
                >
                  PASSED
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}

/* ---------- Direct PDF Spec Sheet Section ---------- */
function DirectManualDownload() {
  return (
    <section
      id="manual"
      className="py-24 md:py-32 border-t relative overflow-hidden"
      style={{ borderColor: "var(--border)" }}
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-10 grid md:grid-cols-12 gap-10">
        <div className="md:col-span-6">
          <Reveal>
            <div
              className="font-mono text-[11px] tabular tracking-[0.16em] uppercase mb-4"
              style={{ color: "var(--gold)" }}
            >
              Ch. 04 &nbsp;/&nbsp; Technical Documentation
            </div>
            <h2
              className="font-serif text-[clamp(36px,5vw,68px)] leading-[0.98] mb-6"
              style={{ fontWeight: 500, letterSpacing: "-0.02em" }}
            >
              Complete technical<br />
              <em style={{ color: "var(--brand)" }}>specification sheet.</em>
            </h2>
            <p
              className="text-base md:text-lg leading-relaxed mb-8 max-w-md"
              style={{ color: "var(--ink-2)" }}
            >
              Full CAD drawings, balance spring metallurgy specs, escapement
              clearance tolerances, and service interval guidelines. Direct PDF.
            </p>
          </Reveal>

          <Reveal delay={0.15}>
            {/* Direct File Download CTA with real metadata specs */}
            <a
              href="#"
              className="btn-primary inline-flex items-start flex-col !gap-1 !py-5 !px-6"
              data-testid="pdf-download-button"
            >
              <span className="flex items-center gap-3">
                <svg
                  width="18"
                  height="18"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.5"
                >
                  <path d="M12 3v13m0 0l-5-5m5 5l5-5M4 21h16" />
                </svg>
                <span className="text-base">Download Technical PDF Spec Sheet</span>
              </span>
              <span
                className="font-mono text-[11px] tabular tracking-[0.1em] ml-[30px]"
                style={{ opacity: 0.85 }}
              >
                Calibre 9021 Manual · v2.4 · 4.2 MB · PDF
              </span>
            </a>

            <p className="mt-4 text-sm max-w-sm" style={{ color: "var(--ink-2)" }}>
              Includes 1:1 scale movement exploded view diagrams.
            </p>
          </Reveal>
        </div>

        <div className="md:col-span-6 flex items-center justify-center">
          <Reveal delay={0.2}>
            <div
              className="p-6 border flex flex-col gap-4 font-mono text-xs tabular"
              style={{
                borderColor: "var(--border)",
                background: "var(--surface)",
                width: "100%",
                maxWidth: 420,
              }}
            >
              <div className="text-[10.5px] uppercase tracking-[0.14em]" style={{ color: "var(--gold)" }}>
                Specification Summary · Calibre 9021
              </div>
              <div className="flex justify-between border-b pb-2">
                <span style={{ color: "var(--ink-2)" }}>Escapement</span>
                <span>Constant-Force Impulse</span>
              </div>
              <div className="flex justify-between border-b pb-2">
                <span style={{ color: "var(--ink-2)" }}>Balance Spring</span>
                <span>Silicon Anti-Magnetic</span>
              </div>
              <div className="flex justify-between border-b pb-2">
                <span style={{ color: "var(--ink-2)" }}>Jewels</span>
                <span>38 Synthetic Rubies</span>
              </div>
              <div className="flex justify-between border-b pb-2">
                <span style={{ color: "var(--ink-2)" }}>Isochronism</span>
                <span>-0.2s / +0.4s per day</span>
              </div>
              <div className="flex justify-between">
                <span style={{ color: "var(--ink-2)" }}>Certification</span>
                <span>COSC + ISO 3159</span>
              </div>
            </div>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

/* ---------- Final CTA ---------- */
function FinalCTA() {
  return (
    <section
      id="specifications"
      className="py-32 md:py-48 border-t relative"
      style={{
        borderColor: "var(--border)",
        background: "var(--surface)",
      }}
    >
      <div className="max-w-[1400px] mx-auto px-6 md:px-10">
        <Reveal>
          <div
            className="font-mono text-[11px] tabular tracking-[0.16em] uppercase mb-6"
            style={{ color: "var(--gold)" }}
          >
            Chronometric Allocation
          </div>
          <h2
            className="font-serif text-[clamp(48px,8vw,132px)] leading-[0.9]"
            style={{
              fontWeight: 500,
              letterSpacing: "-0.025em",
              maxWidth: "18ch",
            }}
          >
            Reserve your <em style={{ color: "var(--brand)" }}>Calibre 9021</em>{" "}
            chronometer <em style={{ color: "var(--gold)" }}>allocation.</em>
          </h2>
          <div className="mt-12 flex flex-wrap items-center gap-6">
            <a href="#calibre" onClick={(e) => scrollToSection(e, "#calibre")} className="btn-primary" data-testid="cta-final-primary">
              Reserve Calibre Allocation
              <svg width="16" height="12" viewBox="0 0 16 12" fill="none">
                <path d="M1 6h13m0 0L9 1m5 5L9 11" stroke="currentColor" strokeWidth="1.5" />
              </svg>
            </a>
            <a href="#manual" onClick={(e) => scrollToSection(e, "#manual")} className="text-sm linky" style={{ color: "var(--ink-2)" }} data-testid="cta-final-secondary">
              or download PDF technical documentation
            </a>
          </div>
        </Reveal>
      </div>
    </section>
  );
}

/* ---------- Footer ---------- */
function Footer() {
  return (
    <footer className="py-10 border-t" style={{ borderColor: "var(--border)" }}>
      <div
        className="max-w-[1400px] mx-auto px-6 md:px-10 flex flex-wrap items-center justify-between gap-6 font-mono text-[11px] tabular tracking-[0.1em] uppercase"
        style={{ color: "var(--ink-2)" }}
      >
        <span>Aethelgard Chronometry · Geneva & Zurich</span>
        <span>COSC & ISO 3159 Certified</span>
        <span>© 2025</span>
      </div>
    </footer>
  );
}

/* ---------- Page ---------- */
export default function AethelgardWatch() {
  useTheme();
  useLenis();

  const [isDark, setIsDark] = useState(false);
  useEffect(() => {
    const check = () =>
      setIsDark(document.documentElement.classList.contains("dark"));
    check();
    const observer = new MutationObserver(check);
    observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    });
    return () => observer.disconnect();
  }, []);

  return (
    <main style={{ background: "var(--bg)" }} data-testid="watch-page">
      <Nav
        onToggle={() => {
          toggleTheme();
          setIsDark(document.documentElement.classList.contains("dark"));
        }}
        isDark={isDark}
      />
      <Hero />
      <EditorialMarquee />
      <CalibresGrid />
      <Pipeline />
      <AuditTable />
      <DirectManualDownload />
      <FinalCTA />
      <Footer />
    </main>
  );
}
