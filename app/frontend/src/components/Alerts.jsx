import React from 'react';
import { AlertTriangle, Info } from 'lucide-react';

export const DisclaimerBanner = () => {
  return (
    <div className="disclaimer-banner">
      <Info size={16} style={{ color: 'var(--brand)', flexShrink: 0, marginTop: '2px' }} />
      <div>
        <strong style={{ color: 'var(--ink)' }}>Educational & Research Purpose Only</strong>
        <br />
        Predictions hold ~10–15% out-of-sample MAPE. Designed for market intelligence, not commercial speculation.
      </div>
    </div>
  );
};

export const TomatoWarning = () => {
  return (
    <div className="alert-box">
      <AlertTriangle size={16} style={{ color: 'var(--gold)', flexShrink: 0, marginTop: '2px' }} />
      <div>
        <strong style={{ color: 'var(--ink)' }}>High Market Volatility Notice</strong>
        <br />
        Tomato prices exhibit rapid seasonal shifts. Forecast trajectory represents model point estimate and confidence bounds.
      </div>
    </div>
  );
};
