import React from 'react';

const CROP_METADATA = {
  potato: { index: '01', name: 'Potato', model: 'ARIMA', price: '₹1,210' },
  onion: { index: '02', name: 'Onion', model: 'ARIMA', price: '₹1,845' },
  tomato: { index: '03', name: 'Tomato', model: 'XGBoost', price: '₹2,320' },
  brinjal: { index: '04', name: 'Brinjal', model: 'XGBoost', price: '₹1,580' }
};

export const VegetableCard = ({ id, isActive, onClick }) => {
  const crop = CROP_METADATA[id] || { index: '00', name: id, model: 'ARIMA', price: '₹0' };

  return (
    <div
      className={`veg-card ${isActive ? 'active' : ''}`}
      onClick={() => onClick(id)}
      role="button"
      tabIndex={0}
    >
      <div className="veg-card-header">
        <span className="veg-index">{crop.index}</span>
        <span className="veg-model">{crop.model}</span>
      </div>
      <div className="veg-name">{crop.name}</div>
      <div className="veg-price">{crop.price}</div>
    </div>
  );
};
