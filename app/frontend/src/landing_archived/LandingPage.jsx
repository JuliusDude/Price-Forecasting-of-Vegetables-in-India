import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Menu, X, Download, TrendingUp, BarChart3, Globe, Leaf, ChevronRight } from 'lucide-react';
import './Landing.css';

const features = [
  {
    icon: <TrendingUp size={28} strokeWidth={1.8} />,
    title: 'Time-Series Predictions',
    desc: 'ARIMA and statistical machine learning models analyze historical Mandi arrival data to forecast vegetable wholesale prices.'
  },
  {
    icon: <Globe size={28} strokeWidth={1.8} />,
    title: 'Multi-Region Mandi Insights',
    desc: 'Access dedicated forecasts for Tamil Nadu regional markets as well as National market averages.'
  },
  {
    icon: <BarChart3 size={28} strokeWidth={1.8} />,
    title: '30-Day Trend Horizon',
    desc: 'Plan harvest sales and purchases with up to 30 days of price projections and upper/lower confidence bands.'
  }
];

const steps = [
  { num: '01', title: 'Select Region', desc: 'Choose between National Mandi Average or Tamil Nadu regional market data.' },
  { num: '02', title: 'Pick a Commodity', desc: 'Select from Potato, Onion, Tomato, or Brinjal — India’s core wholesale crops.' },
  { num: '03', title: 'Inspect Forecast', desc: 'View trend charts, expected target prices per quintal, and daily prediction tables.' }
];

const stats = [
  { value: '4', label: 'Crops Tracked' },
  { value: '2', label: 'Market Regions' },
  { value: '30', label: 'Day Forecasts' },
  { value: 'TNAU', label: 'Research Unit' }
];

const vegCards = [
  { name: 'Potato', color: '#B45309', image: '/assets/crops/potato.jpg', desc: 'Staple crop with consistent Mandi trading volumes.' },
  { name: 'Onion', color: '#BE185D', image: '/assets/crops/onion.jpg', desc: 'High market demand with seasonal supply variations.' },
  { name: 'Tomato', color: '#B91C1C', image: '/assets/crops/tomato.jpg', desc: 'Highly volatile commodity subject to weather shifts.' },
  { name: 'Brinjal', color: '#7E22CE', image: '/assets/crops/brinjal.jpg', desc: 'Regional wholesale market price variations.' }
];

export default function LandingPage() {
  const navigate = useNavigate();
  const [scrolled, setScrolled] = useState(false);
  const [mobileMenu, setMobileMenu] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener('scroll', onScroll);
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const handleDownload = () => {
    const link = document.createElement('a');
    link.href = '/app-debug.apk';
    link.download = 'Crofu.apk';
    link.click();
  };

  return (
    <div className="landing">
      {/* NAV - Solid Deep Emerald */}
      <nav className={`nav ${scrolled ? 'nav--scrolled' : ''}`}>
        <div className="nav__inner">
          <div className="nav__logo">
            <span>Crofu</span>
          </div>
          <div className={`nav__links ${mobileMenu ? 'nav__links--open' : ''}`}>
            <a href="#features" onClick={() => setMobileMenu(false)}>Features</a>
            <a href="#how" onClick={() => setMobileMenu(false)}>How It Works</a>
            <a href="#crops" onClick={() => setMobileMenu(false)}>Crops</a>
            <button className="nav__cta" onClick={() => { setMobileMenu(false); handleDownload(); }}>
              <Download size={16} />
              Download APK
            </button>
          </div>
          <button className="nav__hamburger" onClick={() => setMobileMenu(!mobileMenu)}>
            {mobileMenu ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </nav>

      {/* HERO - Solid Deep Emerald Background (No Gradient) */}
      <section className="hero">
        <div className="hero__content">
          <div className="hero__badge">Tamil Nadu Agricultural University</div>
          <h1 className="hero__title">
            Wholesale Crop Price Intelligence
          </h1>
          <p className="hero__subtitle">
            Forecasting Mandi prices for Indian vegetable markets to empower farmers, buyers, and trade analysts.
          </p>
          <div className="hero__actions">
            <button className="btn btn--primary btn--lg" onClick={() => navigate('/app')}>
              <BarChart3 size={18} />
              Launch Forecast App
            </button>
            <button className="btn btn--outline btn--lg" onClick={handleDownload}>
              <Download size={18} />
              Download Android APK
            </button>
          </div>
          <div className="hero__stats">
            {stats.map((s, i) => (
              <div key={i} className="hero__stat">
                <span className="hero__stat-value">{s.value}</span>
                <span className="hero__stat-label">{s.label}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* FEATURES */}
      <section className="section features" id="features">
        <div className="container">
          <div className="section__header">
            <span className="section__tag">Why Crofu</span>
            <h2 className="section__title">Data-Driven Mandi Price Forecasting</h2>
            <p className="section__desc">
              Built on historical market arrivals and ARIMA statistical models to deliver reliable wholesale trend projections.
            </p>
          </div>
          <div className="features__grid">
            {features.map((f, i) => (
              <div key={i} className="feature-card">
                <div className="feature-card__icon">{f.icon}</div>
                <h3 className="feature-card__title">{f.title}</h3>
                <p className="feature-card__desc">{f.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="section how" id="how">
        <div className="container">
          <div className="section__header">
            <span className="section__tag">How It Works</span>
            <h2 className="section__title">Three Steps to Mandi Price Clarity</h2>
          </div>
          <div className="how__grid">
            {steps.map((s, i) => (
              <div key={i} className="step">
                <div className="step__num">{s.num}</div>
                <h3 className="step__title">{s.title}</h3>
                <p className="step__desc">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CROPS */}
      <section className="section crops" id="crops">
        <div className="container">
          <div className="section__header">
            <span className="section__tag">Supported Commodities</span>
            <h2 className="section__title">Track Key Vegetable Crops</h2>
            <p className="section__desc">
              Monitoring India’s most traded Mandi commodities with dedicated statistical models.
            </p>
          </div>
          <div className="crops__grid">
            {vegCards.map((v, i) => (
              <div key={i} className="crop-card-landing">
                <div className="crop-card-landing__img">
                  <img src={v.image} alt={v.name} />
                </div>
                <h3 className="crop-card-landing__name">{v.name}</h3>
                <p className="crop-card-landing__desc">{v.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA SECTION */}
      <section className="section cta-section">
        <div className="container">
          <div className="cta-section__inner">
            <h2 className="cta-section__title">Start Tracking Mandi Trends Today</h2>
            <p className="cta-section__desc">
              Access AI price predictions for Tamil Nadu and National wholesale markets.
            </p>
            <div className="cta-section__actions">
              <button className="btn btn--primary btn--lg" onClick={() => navigate('/app')}>
                Launch App
                <ChevronRight size={18} />
              </button>
              <button className="btn btn--outline btn--lg" onClick={handleDownload}>
                <Download size={18} />
                Download APK
              </button>
            </div>
            <p className="cta-section__note">Educational & Research Purpose · No Registration Required</p>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="footer">
        <div className="container">
          <div className="footer__inner">
            <div className="footer__brand">
              <div className="footer__logo">
                <span>Crofu</span>
              </div>
              <p className="footer__tagline">Mandi price intelligence for Indian vegetable markets.</p>
            </div>
            <div className="footer__links">
              <div className="footer__col">
                <h4>Application</h4>
                <a href="#features">Features</a>
                <a href="#how">How It Works</a>
                <a href="#crops">Commodities</a>
              </div>
              <div className="footer__col">
                <h4>Access</h4>
                <a href="/app">Launch App</a>
                <a href="#" onClick={(e) => { e.preventDefault(); handleDownload(); }}>Download APK</a>
              </div>
            </div>
          </div>
          <div className="footer__bottom">
            <span>&copy; 2026 Crofu. Tamil Nadu Agricultural University. Educational research purpose.</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
