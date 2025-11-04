import React from 'react';
import AutoApplyButton from './components/AutoApplyButton';
import './App.css';

function App() {
  return (
    <div className="App">
      <AutoApplyButton maxApplications={10} />
    </div>
  );
}

export default App;
