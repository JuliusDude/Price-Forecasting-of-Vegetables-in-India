import React, { useState, useEffect } from 'react';
import { Routes, Route } from 'react-router-dom';
import axios from 'axios';
import { DisclaimerBanner, TomatoWarning } from './components/Alerts';
import { VegetableCard } from './components/VegetableCard';
import { ForecastChart } from './components/ForecastChart';
import { Settings, X, Moon, Sun } from 'lucide-react';

function ForecastApp() {
  const [region, setRegion] = useState('national');
  const [vegetable, setVegetable] = useState('potato');
  const [days, setDays] = useState(14);
  const [theme, setTheme] = useState(() => localStorage.getItem('crofu_app_theme') || 'light');

  const [apiUrl, setApiUrl] = useState(() => {
    return localStorage.getItem('agri_api_url') || 'http://127.0.0.1:8000';
  });
  const [showSettings, setShowSettings] = useState(false);
  const [tempUrl, setTempUrl] = useState(apiUrl);

  const [forecastData, setForecastData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('crofu_app_theme', theme);
    const metaThemeColor = document.querySelector('meta[name="theme-color"]');
    if (metaThemeColor) {
      metaThemeColor.setAttribute('content', theme === 'dark' ? '#0F1613' : '#204A38');
    }
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => (prev === 'light' ? 'dark' : 'light'));
  };

  useEffect(() => {
    const fetchForecast = async () => {
      setIsLoading(true);
      setError(null);
      try {
        const response = await axios.get(`${apiUrl}/predict/${region}/${vegetable}?days=${days}`);
        setForecastData(response.data);
      } catch (err) {
        console.error(err);
        setError(`Failed to connect to backend server. Ensure server is active at: ${apiUrl}`);
      } finally {
        setIsLoading(false);
      }
    };
    fetchForecast();
  }, [region, vegetable, days, apiUrl]);

  const saveSettings = () => {
    localStorage.setItem('agri_api_url', tempUrl);
    setApiUrl(tempUrl);
    setShowSettings(false);
  };

  return (
    <div className="app-container">
      {/* Header */}
      <header className="app-header">
        <a href="#" className="brand-logo">
          CroFu<span className="brand-dot">.</span>
        </a>

        <div className="header-actions">
          <button
            onClick={toggleTheme}
            className="btn-icon"
            aria-label="Toggle Theme"
            title="Toggle Light/Dark Theme"
          >
            {theme === 'light' ? <Moon size={18} /> : <Sun size={18} />}
          </button>

          <button
            className="btn-icon"
            onClick={() => { setTempUrl(apiUrl); setShowSettings(true); }}
            aria-label="API Settings"
            title="Configure API Server URL"
          >
            <Settings size={18} />
          </button>
        </div>
      </header>

      {/* Settings Modal Sheet */}
      {showSettings && (
        <div className="settings-overlay">
          <div className="settings-modal">
            <div className="settings-header">
              <h3>API Configuration</h3>
              <button className="btn-icon" onClick={() => setShowSettings(false)}>
                <X size={18} />
              </button>
            </div>
            <div className="settings-body">
              <label className="font-mono text-xs" style={{ color: 'var(--text-sub)' }}>API Server URL</label>
              <input
                type="text"
                value={tempUrl}
                onChange={(e) => setTempUrl(e.target.value)}
                placeholder="e.g., http://127.0.0.1:8000"
              />
              <div className="font-mono text-xs" style={{ color: 'var(--text-muted)', marginBottom: '16px', lineHeight: '1.6' }}>
                • <strong>http://127.0.0.1:8000</strong> — Local browser testing.<br />
                • <strong>http://10.0.2.2:8000</strong> — Android Emulator.<br />
                • Or enter network URL (e.g., http://192.168.x.x:8000).
              </div>
              <button className="save-btn" onClick={saveSettings}>Save Configuration</button>
            </div>
          </div>
        </div>
      )}

      {/* Main Content */}
      <main className="main-content">
        {/* Live status badge */}
        <div className="flex items-center justify-between font-mono text-xs tabular" style={{ color: 'var(--text-sub)' }}>
          <span>
            <span style={{ color: 'var(--positive)' }}>●</span> Live · Agmarknet Scraped
          </span>
          <span>
            {forecastData?.model_last_updated ? `Updated: ${forecastData.model_last_updated}` : 'Daily Batch Grid'}
          </span>
        </div>

        {/* Region Segmented Toggle */}
        <div className="region-toggle">
          <button
            className={`region-btn ${region === 'national' ? 'active' : ''}`}
            onClick={() => setRegion('national')}
          >
            National Mandi Avg
          </button>
          <button
            className={`region-btn ${region === 'tn' ? 'active' : ''}`}
            onClick={() => setRegion('tn')}
          >
            Tamil Nadu Markets
          </button>
        </div>

        {/* Crop Selection Section */}
        <div>
          <div className="font-serif text-sm font-semibold mb-2" style={{ color: 'var(--text-sub)', letterSpacing: '0.05em', textTransform: 'uppercase' }}>
            Select Crop Commodity
          </div>
          <div className="vegetable-grid">
            {['potato', 'onion', 'tomato', 'brinjal'].map(veg => (
              <VegetableCard
                key={veg}
                id={veg}
                isActive={vegetable === veg}
                onClick={setVegetable}
              />
            ))}
          </div>
        </div>

        {vegetable === 'tomato' && <TomatoWarning />}

        {/* Forecast Chart Panel */}
        <div className="chart-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', flexWrap: 'wrap', gap: '8px' }}>
            <h2 className="section-title">
              {vegetable.charAt(0).toUpperCase() + vegetable.slice(1)} Forecast
            </h2>
            <span className="font-mono text-xs" style={{ color: 'var(--text-muted)' }}>
              Market: {region === 'national' ? 'National Average' : 'Tamil Nadu'}
            </span>
          </div>

          {/* Horizon Selection */}
          <div className="horizon-bar">
            <span className="font-mono text-xs" style={{ color: 'var(--text-sub)' }}>
              Horizon: <strong style={{ color: 'var(--brand)' }}>+{days} Days</strong>
            </span>
            <div className="horizon-pills">
              <button className={`pill-btn ${days === 7 ? 'active' : ''}`} onClick={() => setDays(7)}>7D</button>
              <button className={`pill-btn ${days === 14 ? 'active' : ''}`} onClick={() => setDays(14)}>14D</button>
              <button className={`pill-btn ${days === 30 ? 'active' : ''}`} onClick={() => setDays(30)}>30D</button>
            </div>
          </div>
          <input
            type="range"
            min="1"
            max="30"
            value={days}
            onChange={(e) => setDays(parseInt(e.target.value))}
          />

          {isLoading ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '48px 0', gap: '12px', color: 'var(--text-muted)', fontSize: '13px' }}>
              <div style={{ width: '28px', height: '28px', border: '3px solid var(--border)', borderTopColor: 'var(--brand)', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }}></div>
              <span className="font-mono">Analyzing market arrival series...</span>
            </div>
          ) : error ? (
            <div className="alert-box" style={{ marginTop: '16px' }}>
              <div className="font-mono text-xs">{error}</div>
            </div>
          ) : forecastData && (
            <>
              <ForecastChart data={forecastData.prices} />

              <div className="summary-grid">
                <div className="summary-item">
                  <span className="summary-label">Observed Price</span>
                  <span className="summary-value font-mono">
                    ₹{forecastData.last_observed_price?.toFixed(2)}
                  </span>
                  <span className="summary-label" style={{ fontSize: '9px' }}>
                    INR / quintal
                  </span>
                </div>
                <div className="summary-item">
                  <span className="summary-label">+{days}-Day Target</span>
                  <span className="summary-value font-mono" style={{ color: 'var(--gold)' }}>
                    ₹{forecastData.prices[forecastData.prices.length - 1]?.price?.toFixed(2)}
                  </span>
                  {forecastData.prices[forecastData.prices.length - 1]?.price >= forecastData.last_observed_price ? (
                    <span className="trend-badge trend-up">▲ Trending Up</span>
                  ) : (
                    <span className="trend-badge trend-down">▼ Trending Down</span>
                  )}
                </div>
              </div>
            </>
          )}
        </div>

        {/* Prediction Data Table */}
        {forecastData && !isLoading && !error && (
          <div className="chart-card">
            <h2 className="section-title mb-2">Daily Prediction Schedule</h2>
            <div className="forecast-table-container">
              <table className="forecast-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Price (₹/Qtl)</th>
                    <th>95% Bounds</th>
                    <th>Change</th>
                  </tr>
                </thead>
                <tbody>
                  {forecastData.prices.map((p, idx) => {
                    const prevPrice = idx === 0 ? forecastData.last_observed_price : forecastData.prices[idx - 1].price;
                    const diff = p.price - prevPrice;
                    const pctChange = prevPrice > 0 ? (diff / prevPrice) * 100 : 0;
                    return (
                      <tr key={p.day}>
                        <td>{new Date(p.date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })}</td>
                        <td className="font-semibold">₹{p.price.toFixed(2)}</td>
                        <td style={{ color: 'var(--text-muted)' }}>₹{p.low.toFixed(0)} – ₹{p.high.toFixed(0)}</td>
                        <td style={{ color: pctChange >= 0 ? 'var(--positive)' : 'var(--negative)', fontWeight: 600 }}>
                          {pctChange >= 0 ? '▲ +' : '▼ '}{pctChange.toFixed(2)}%
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </main>

      <DisclaimerBanner />
    </div>
  );
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<ForecastApp />} />
      <Route path="/app" element={<ForecastApp />} />
    </Routes>
  );
}

export default App;
