import React from 'react';
import ReactDOM from 'react-dom/client';

const Options = () => {
  return (
    <div style={{ padding: '24px' }}>
      <h1>SmartTrust Settings</h1>
      <p>Configure your protection preferences here.</p>
    </div>
  );
};

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <Options />
  </React.StrictMode>
);
