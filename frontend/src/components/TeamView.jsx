import { useState, useEffect, useCallback } from 'react'
import { getOrders, updateOrderStatus, getRoomPulse, getFeedback, resetDemo } from '../api.js'

const STATUS_COLS = ['queued', 'preparing', 'ready']
const STATUS_NEXT = { queued: 'preparing', preparing: 'ready' }
const STATUS_LABEL = { queued: 'Queued', preparing: 'In Prep', ready: 'Ready at Bar ☕' }
const STATUS_BORDER = { queued: '#d97706', preparing: '#3b82f6', ready: '#10b981' }
const MOOD_EMOJI = { delighted: '✨', relaxed: '😌', focused: '⚡', low_energy: '😴', rushed: '🏃', comfortable: '🌿' }

function SentimentGauge({ score }) {
  const color = score >= 75 ? '#10b981' : score >= 55 ? '#f59e0b' : '#ef4444'
  const angle = -90 + (score / 100) * 180
  return (
    <div className="gauge-wrap">
      <svg viewBox="0 0 120 70" width="150">
        <path d="M10,60 A50,50 0 0,1 110,60" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="10" strokeLinecap="round" />
        <path
          d="M10,60 A50,50 0 0,1 110,60"
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={`${(score/100)*157} 157`}
        />
        <line x1="60" y1="60" x2="60" y2="24"
          stroke={color} strokeWidth="3" strokeLinecap="round"
          transform={`rotate(${angle}, 60, 60)`}
        />
        <circle cx="60" cy="60" r="4" fill={color} />
        <text x="60" y="58" textAnchor="middle" fontSize="13" fontWeight="bold" fill={color}>{score}</text>
      </svg>
      <div className="gauge-score-sub" style={{ color }}>
        {score >= 75 ? '🌿 Vibey & Harmonious' : score >= 55 ? '⚖️ Steady Flow' : '⚠️ Attention Required'}
      </div>
    </div>
  )
}

function BaristaOrderCard({ order, onAdvance }) {
  const next = STATUS_NEXT[order.status]
  const waitMin = order.estimated_wait_minutes ?? '?'
  const isLate = order.status !== 'ready' && typeof order.estimated_wait_minutes === 'number' && order.estimated_wait_minutes > 10

  return (
    <div className={`barista-ticket ${isLate ? 'barista-ticket--late' : ''}`}>
      <div className="ticket-top">
        <span className="ticket-id">#{order.ticket_number}</span>
        <span className="ticket-customer">{order.customer_name}</span>
        {isLate && <span className="late-chip">Delayed</span>}
      </div>

      <ul className="ticket-items">
        {order.items?.map((item, i) => (
          <li key={i}>
            <strong>{item.quantity}×</strong> {item.name || item.item_id}
            {item.customizations?.length > 0 && (
              <span className="ticket-customs"> ({item.customizations.join(', ')})</span>
            )}
          </li>
        ))}
      </ul>

      <div className="ticket-footer">
        <span className="ticket-time">⏱ ~{waitMin}m wait</span>
        {next && (
          <button
            className="advance-ticket-btn"
            onClick={() => onAdvance(order.id, next)}
          >
            Mark {STATUS_LABEL[next]} ➔
          </button>
        )}
      </div>
    </div>
  )
}

export default function TeamView() {
  const [orders, setOrders] = useState([])
  const [roomPulse, setRoomPulse] = useState(null)
  const [feedback, setFeedback] = useState([])
  const [pulseLoading, setPulseLoading] = useState(false)
  const [resetting, setResetting] = useState(false)

  const fetchOrders = useCallback(async () => {
    try { setOrders(await getOrders()) } catch {}
  }, [])

  const fetchPulse = useCallback(async () => {
    setPulseLoading(true)
    try { setRoomPulse(await getRoomPulse()) } catch {}
    finally { setPulseLoading(false) }
  }, [])

  const fetchFeedback = useCallback(async () => {
    try { setFeedback(await getFeedback()) } catch {}
  }, [])

  useEffect(() => {
    fetchOrders(); fetchPulse(); fetchFeedback()
    const oId = setInterval(fetchOrders, 8000)
    const pId = setInterval(fetchPulse, 20000)
    const fId = setInterval(fetchFeedback, 12000)
    return () => { clearInterval(oId); clearInterval(pId); clearInterval(fId) }
  }, [fetchOrders, fetchPulse, fetchFeedback])

  const advanceOrder = async (id, newStatus) => {
    try {
      await updateOrderStatus(id, newStatus)
      await fetchOrders()
    } catch { alert('Failed to update ticket status') }
  }

  const handleReset = async () => {
    if (!confirm('Reset all demo orders and feedback to fresh state?')) return
    setResetting(true)
    try {
      await resetDemo()
      await Promise.all([fetchOrders(), fetchPulse(), fetchFeedback()])
    } catch { alert('Reset failed') }
    finally { setResetting(false) }
  }

  const byStatus = STATUS_COLS.reduce((acc, s) => ({ ...acc, [s]: orders.filter(o => o.status === s) }), {})
  const activeOrdersCount = orders.filter(o => o.status !== 'ready').length

  return (
    <div className="barista-view">
      {/* Console Topbar */}
      <div className="console-topbar">
        <div>
          <h2 className="console-heading">🧑‍🍳 Barista Command Console</h2>
          <p className="console-sub">Live Ticket Flow · Firestore Sync · Gemini Room Intelligence</p>
        </div>
        <div className="console-actions">
          <span className="live-pill">
            <span className="live-dot" /> LIVE FIRESTORE
          </span>
          <button className="reset-demo-btn" onClick={handleReset} disabled={resetting}>
            {resetting ? 'Resetting…' : '🔄 Reset Demo State'}
          </button>
        </div>
      </div>

      <div className="console-layout">
        {/* ── Left: Kanban Ticket Columns ── */}
        <section className="kanban-section">
          <div className="section-title-row">
            <h3>Active Queue Tickets</h3>
            <span className="ticket-badge">{activeOrdersCount} in progress</span>
          </div>

          <div className="kanban-grid">
            {STATUS_COLS.map(col => (
              <div key={col} className="kanban-column">
                <div className="kanban-col-head" style={{ borderTopColor: STATUS_BORDER[col] }}>
                  <span className="col-name">{STATUS_LABEL[col]}</span>
                  <span className="col-count">{byStatus[col].length}</span>
                </div>
                <div className="kanban-card-stack">
                  {byStatus[col].map(o => (
                    <BaristaOrderCard key={o.id} order={o} onAdvance={advanceOrder} />
                  ))}
                  {byStatus[col].length === 0 && (
                    <div className="kanban-empty-slot">No tickets in this lane</div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* ── Right: Understand the Room Intelligence ── */}
        <aside className="intelligence-aside">
          {/* Room Pulse Card */}
          <div className="intel-card">
            <div className="intel-card-header">
              <div>
                <h3>🎯 Gemini Room Pulse</h3>
                <span className="intel-sub">Synthesized from customer sentiment & station waits</span>
              </div>
              <button className="refresh-pulse-btn" onClick={fetchPulse} disabled={pulseLoading}>
                {pulseLoading ? '…' : '↻ Refresh'}
              </button>
            </div>

            {roomPulse ? (
              <div className="intel-body">
                <div className="gauge-and-stats">
                  <SentimentGauge score={roomPulse.sentiment_score ?? 75} />
                  <div className="intel-stats-grid">
                    <div className="intel-stat-box">
                      <span className="stat-label">Mood Vibe</span>
                      <strong className="stat-val">{roomPulse.mood_label || 'Comfortable'}</strong>
                    </div>
                    <div className="intel-stat-box">
                      <span className="stat-label">Avg Guest Rating</span>
                      <strong className="stat-val">★ {roomPulse.average_rating?.toFixed(1) || '4.5'}</strong>
                    </div>
                    <div className="intel-stat-box">
                      <span className="stat-label">Active Orders</span>
                      <strong className="stat-val">{roomPulse.active_orders_count ?? activeOrdersCount}</strong>
                    </div>
                    <div className="intel-stat-box">
                      <span className="stat-label">Delayed Tickets</span>
                      <strong className="stat-val" style={{ color: (roomPulse.delayed_orders_count||0) > 0 ? '#ef4444' : '#10b981' }}>
                        {roomPulse.delayed_orders_count ?? 0}
                      </strong>
                    </div>
                  </div>
                </div>

                {roomPulse.headline && (
                  <div className="pulse-quote">
                    "{roomPulse.headline}"
                  </div>
                )}

                {roomPulse.top_praise?.length > 0 && (
                  <div className="pulse-factor-row">
                    <span className="factor-title">Highlights:</span>
                    <div className="factor-chips">
                      {roomPulse.top_praise.map((t, i) => (
                        <span key={i} className="chip-praise">✓ {t}</span>
                      ))}
                    </div>
                  </div>
                )}

                {roomPulse.friction_points?.length > 0 && (
                  <div className="pulse-factor-row">
                    <span className="factor-title">Watchouts:</span>
                    <div className="factor-chips">
                      {roomPulse.friction_points.map((t, i) => (
                        <span key={i} className="chip-friction">⚠ {t}</span>
                      ))}
                    </div>
                  </div>
                )}

                {roomPulse.recommended_actions?.length > 0 && (
                  <div className="actions-box">
                    <strong>Recommended Barista Actions:</strong>
                    <ol>
                      {roomPulse.recommended_actions.map((act, i) => (
                        <li key={i}>{act}</li>
                      ))}
                    </ol>
                  </div>
                )}

                <div className="intel-model-tag">
                  ⚡ Model: {roomPulse.powered_by || 'gemini-3.5-flash'} on Google Cloud Agent Platform
                </div>
              </div>
            ) : (
              <div className="intel-loading">Synthesizing room sentiments...</div>
            )}
          </div>

          {/* Real-time Guest Feedback Log */}
          <div className="intel-card feedback-stream-card">
            <h3>💬 Live Guest Feedback</h3>
            <div className="feedback-list">
              {feedback.slice(0, 4).map((f, i) => (
                <div key={i} className="stream-item">
                  <span className="stream-mood">{MOOD_EMOJI[f.mood] || '✨'}</span>
                  <div className="stream-content">
                    <div className="stream-meta">
                      <strong>{f.customer_name}</strong>
                      <span className="stream-stars">{'★'.repeat(f.rating || 5)}</span>
                    </div>
                    {f.comment && <p className="stream-text">"{f.comment}"</p>}
                  </div>
                </div>
              ))}
              {feedback.length === 0 && (
                <div className="stream-empty">No feedback entries recorded yet.</div>
              )}
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
