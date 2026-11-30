import { useState } from 'react'
import CustomerView from './components/CustomerView'
import TeamView from './components/TeamView'
import LoFiPlayer from './components/LoFiPlayer'
import './index.css'

export default function App() {
  const [mode, setMode] = useState('customer') // 'customer' | 'team'

  return (
    <div className="app-shell">
      {/* Top Navbar */}
      <header className="cafe-header">
        <div className="cafe-brand">
          <div className="cafe-logo-wrap">
            <span className="cafe-logo">☕</span>
            <span className="cafe-pulse-dot" />
          </div>
          <div>
            <div className="cafe-title">Solstice Roastery</div>
            <div className="cafe-subtitle">Aesthetic Specialty Coffee · Powered by Google Gemini 3.5 Flash</div>
          </div>
        </div>

        <div className="header-actions">
          {/* Lo-Fi Background Sound Generator */}
          <LoFiPlayer />

          {/* Customer / Team Console Mode Toggle */}
          <div className="mode-toggle">
            {[['customer', '🌿 Customer Experience'], ['team', '🧑‍🍳 Barista Console']].map(([m, label]) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`mode-btn ${mode === m ? 'mode-btn--active' : ''}`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <main className="cafe-main">
        {mode === 'customer' ? <CustomerView /> : <TeamView />}
      </main>

      {/* Vibey Footer */}
      <footer className="cafe-footer">
        <div className="footer-content">
          <span>🌿 Handcrafted Single Origins & Seasonal Botanical Roasts</span>
          <span className="footer-dot">•</span>
          <span>Google Cloud Agent Platform · Vertex AI · Cloud Run · Firestore</span>
          <span className="footer-dot">•</span>
          <span>Fast, Zero-Waste & Mindfully Prepared</span>
        </div>
      </footer>
    </div>
  )
}
