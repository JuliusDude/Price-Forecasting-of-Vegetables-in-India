// Aethelgard Calibre 9021 Timing Deviation Data
// Rate variance in seconds per day (s/day). Observed 30 days, Forecast 14 days under thermal fluctuation.

export const OBSERVED_DEVIATION = [
  -0.18, -0.15, -0.22, -0.10, -0.05, 0.02, 0.08, 0.12, 0.05, -0.08,
  -0.14, -0.20, -0.15, -0.02, 0.05, 0.10, 0.18, 0.22, 0.15, 0.08,
  0.02, -0.10, -0.18, -0.25, -0.20, -0.12, -0.04, 0.06, 0.14, 0.20
];

export const FORECAST_DEVIATION = [
  { d: 1, p: 0.22, lo: 0.10, hi: 0.34 },
  { d: 2, p: 0.25, lo: 0.11, hi: 0.39 },
  { d: 3, p: 0.28, lo: 0.12, hi: 0.44 },
  { d: 4, p: 0.30, lo: 0.12, hi: 0.48 },
  { d: 5, p: 0.32, lo: 0.11, hi: 0.53 },
  { d: 6, p: 0.34, lo: 0.10, hi: 0.58 },
  { d: 7, p: 0.36, lo: 0.08, hi: 0.64 },
  { d: 8, p: 0.37, lo: 0.06, hi: 0.68 },
  { d: 9, p: 0.38, lo: 0.04, hi: 0.72 },
  { d: 10, p: 0.39, lo: 0.02, hi: 0.76 },
  { d: 11, p: 0.40, lo: 0.00, hi: 0.80 },
  { d: 12, p: 0.40, lo: -0.02, hi: 0.82 },
  { d: 13, p: 0.40, lo: -0.04, hi: 0.84 },
  { d: 14, p: 0.40, lo: -0.06, hi: 0.86 }
];

export const CALIBRES = [
  {
    key: "c9021",
    index: "01",
    label: "Calibre 9021",
    type: "Constant-Force Escapement",
    frequency: "28,800 VPH (4Hz)",
    powerReserve: "72 Hours",
    variance: "-0.2s / +0.4s",
    img: "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=900&q=80&auto=format"
  },
  {
    key: "c9030",
    index: "02",
    label: "Calibre 9030",
    type: "Triple-Axis Tourbillon",
    frequency: "21,600 VPH (3Hz)",
    powerReserve: "96 Hours",
    variance: "-0.1s / +0.3s",
    img: "https://images.unsplash.com/photo-1522335789203-aabd1fc54bc9?w=900&q=80&auto=format"
  },
  {
    key: "c9045",
    index: "03",
    label: "Calibre 9045",
    type: "Annual Calendar Chronograph",
    frequency: "28,800 VPH (4Hz)",
    powerReserve: "65 Hours",
    variance: "-0.4s / +0.6s",
    img: "https://images.unsplash.com/photo-1547996160-01ff74742fd0?w=900&q=80&auto=format"
  },
  {
    key: "c9060",
    index: "04",
    label: "Calibre 9060",
    type: "Dual-Time GMT Worldtimer",
    frequency: "28,800 VPH (4Hz)",
    powerReserve: "80 Hours",
    variance: "-0.3s / +0.5s",
    img: "https://images.unsplash.com/photo-1524805444758-089113d48a6d?w=900&q=80&auto=format"
  }
];

export const ISO_AUDIT_LOG = [
  { date: "2025-11-12", angle: "Dial Up (0°)", temp: "23°C", rate: "+0.12 s/d", amp: "318°", status: "COSC PASSED" },
  { date: "2025-11-12", angle: "Dial Down (180°)", temp: "23°C", rate: "-0.08 s/d", amp: "314°", status: "COSC PASSED" },
  { date: "2025-11-13", angle: "Crown Left (90°)", temp: "8°C", rate: "-0.18 s/d", amp: "295°", status: "COSC PASSED" },
  { date: "2025-11-13", angle: "Crown Up (270°)", temp: "38°C", rate: "+0.28 s/d", amp: "302°", status: "COSC PASSED" }
];
