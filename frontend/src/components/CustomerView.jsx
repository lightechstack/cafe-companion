import { useState, useEffect, useRef, useCallback } from 'react'
import { getMenu, getOrders, getWaitSummary, createOrder, addFeedback, chat } from '../api.js'

const CATEGORIES = ['All', 'Hot Coffee', 'Cold Drinks', 'Tea & Matcha', 'Bakery & Bites']
const MOOD_OPTIONS = ['😊 Delighted', '😌 Relaxed', '⚡ Focused', '😴 Low Energy', '✨ Inspired']
const STATUS_STEPS = ['queued', 'preparing', 'ready']
const STATUS_LABEL = { queued: 'Ticket Received', preparing: 'Artisan Barista Preparing', ready: '☕ Ready at Counter!' }

function WaitBar({ hour, minutes, isBest }) {
  const pct = Math.min(100, Math.max(12, (minutes / 18) * 100))
  return (
    <div className="wait-bar-row" title={`${hour}:00 — ~${minutes} min wait`}>
      <span className="wait-bar-label">{String(hour).padStart(2,'0')}:00</span>
      <div className="wait-bar-track">
        <div
          className="wait-bar-fill"
          style={{ 
            width: `${pct}%`, 
            background: isBest 
              ? 'linear-gradient(90deg, #10b981, #059669)' 
              : 'linear-gradient(90deg, #d97706, #b45309)' 
          }}
        />
      </div>
      <span className="wait-bar-val">{minutes}m</span>
      {isBest && <span className="badge badge-best">Best Window</span>}
    </div>
  )
}

function OrderTracker({ orderId, customerName }) {
  const [order, setOrder] = useState(null)
  useEffect(() => {
    if (!orderId) return
    const poll = async () => {
      try {
        const orders = await getOrders()
        const found = orders.find(o => o.id === orderId)
        if (found) setOrder(found)
      } catch {}
    }
    poll()
    const id = setInterval(poll, 6000)
    return () => clearInterval(id)
  }, [orderId])

  if (!order) return null
  const stepIdx = STATUS_STEPS.indexOf(order.status)

  return (
    <div className="order-tracker-card">
      <div className="tracker-header">
        <div className="tracker-ticket">Ticket #{order.ticket_number}</div>
        <div className="tracker-name">Guest: <strong>{customerName}</strong></div>
      </div>
      <div className="tracker-steps">
        {STATUS_STEPS.map((s, i) => (
          <div key={s} className={`tracker-step ${i <= stepIdx ? 'tracker-step--done' : ''} ${i === stepIdx ? 'tracker-step--active' : ''}`}>
            <div className="tracker-dot">
              {i < stepIdx ? '✓' : i === stepIdx ? '☕' : i + 1}
            </div>
            <span className="tracker-step-title">{STATUS_LABEL[s]}</span>
          </div>
        ))}
      </div>
      {order.status === 'ready' ? (
        <div className="tracker-ready-banner">
          🎉 Your order is handcrafted and ready at the pick-up station!
        </div>
      ) : (
        <div className="tracker-wait-hint">
          ⏱ Estimated wait: ~{order.estimated_wait_minutes ?? 4} minutes
        </div>
      )}
    </div>
  )
}

export default function CustomerView() {
  const [tab, setTab] = useState('chat')
  const [customerName, setCustomerName] = useState('Maya')

  // Chat
  const [messages, setMessages] = useState([
    { 
      role: 'assistant', 
      text: "Welcome to Solstice Roastery 🌿☕ I'm your AI Barista powered by Gemini 3.5 Flash.\n\nLooking for something comforting, high-caffeine, low-sugar, or dairy-free? I can recommend custom drinks, tell you live counter waits, and prepare your order!" 
    }
  ])
  const [input, setInput] = useState('')
  const [chatLoading, setChatLoading] = useState(false)
  const [placedOrderId, setPlacedOrderId] = useState(null)
  const msgEndRef = useRef(null)

  // Menu & Cart
  const [menu, setMenu] = useState([])
  const [category, setCategory] = useState('All')
  const [cart, setCart] = useState([])

  // Wait
  const [waitSummary, setWaitSummary] = useState(null)

  // Feedback
  const [fbRating, setFbRating] = useState(5)
  const [fbMood, setFbMood] = useState(MOOD_OPTIONS[0])
  const [fbComment, setFbComment] = useState('')
  const [fbSent, setFbSent] = useState(false)

  useEffect(() => { msgEndRef.current?.scrollIntoView({ behavior: 'smooth' }) }, [messages])

  useEffect(() => {
    getMenu().then(setMenu).catch(() => {})
    getWaitSummary().then(setWaitSummary).catch(() => {})
  }, [])

  const sendChat = useCallback(async (msgText) => {
    const textToSend = msgText || input
    if (!textToSend.trim() || chatLoading) return
    setInput('')
    setMessages(m => [...m, { role: 'user', text: textToSend }])
    setChatLoading(true)
    try {
      // Build conversation history format
      const history = messages.slice(-10).map(m => ({
        role: m.role === 'assistant' ? 'assistant' : 'user',
        content: m.text
      }))
      const res = await chat({ customer_name: customerName, message: textToSend, history })
      setMessages(m => [...m, { role: 'assistant', text: res.reply }])
      if (res.placed_order && res.placed_order.id) {
        setPlacedOrderId(res.placed_order.id)
      }
    } catch {
      setMessages(m => [...m, { role: 'assistant', text: '⚠️ Connection blip with the Roastery server. Please try again!' }])
    } finally {
      setChatLoading(false)
    }
  }, [input, chatLoading, customerName, messages])

  const onKeyDown = e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendChat() } }

  const filtered = category === 'All' ? menu : menu.filter(i => i.category === category)
  const addToCart = item => setCart(c => {
    const ex = c.find(x => x.id === item.id)
    return ex ? c.map(x => x.id === item.id ? { ...x, qty: x.qty + 1 } : x) : [...c, { ...item, qty: 1 }]
  })
  const removeFromCart = id => setCart(c => c.filter(x => x.id !== id))

  const [orderLoading, setOrderLoading] = useState(false)
  const submitOrder = async () => {
    if (!cart.length || orderLoading) return
    setOrderLoading(true)
    try {
      const items = cart.map(x => ({ item_id: x.id, quantity: x.qty, customizations: [] }))
      const res = await createOrder({ customer_name: customerName, items, source: 'menu' })
      setPlacedOrderId(res.id)
      setCart([])
      setTab('chat')
    } catch {
      alert('Could not place order. Please check connection.')
    } finally {
      setOrderLoading(false)
    }
  }

  const submitFeedback = async () => {
    try {
      await addFeedback({
        customer_name: customerName,
        rating: fbRating,
        mood: fbMood.replace(/^[^\w]+/, '').trim().toLowerCase(),
        comment: fbComment
      })
      setFbSent(true)
    } catch {}
  }

  const cartTotal = cart.reduce((s, x) => s + x.price * x.qty, 0)

  return (
    <div className="customer-container">
      {/* Guest Greeting Bar */}
      <div className="guest-bar">
        <div className="guest-profile">
          <span className="guest-avatar">👤</span>
          <div>
            <span className="guest-tag">Welcome,</span>
            <input
              className="guest-input"
              value={customerName}
              onChange={e => setCustomerName(e.target.value)}
              placeholder="Your name"
            />
          </div>
        </div>
        <div className="current-vibe-pill">
          <span className="vibe-indicator" />
          <span>Solstice Artisan Roastery · Open & Brewing</span>
        </div>
      </div>

      {/* Navigation Tabs */}
      <nav className="nav-pill-tabs">
        {[
          ['chat', '🤖 AI Barista Concierge'],
          ['menu', '☕ Visual Menu'],
          ['order', '🛒 Bag & Order'],
          ['wait', '⏱ Wait & Forecasts']
        ].map(([k, label]) => (
          <button
            key={k}
            className={`pill-tab ${tab === k ? 'pill-tab--active' : ''}`}
            onClick={() => setTab(k)}
          >
            {label}
            {k === 'order' && cart.length > 0 && (
              <span className="cart-badge">{cart.reduce((s,x)=>s+x.qty,0)}</span>
            )}
          </button>
        ))}
      </nav>

      {/* ── 1. AI Barista Chat Tab ── */}
      {tab === 'chat' && (
        <section className="chat-card">
          <div className="chat-thread">
            {messages.map((m, i) => (
              <div key={i} className={`chat-row chat-row--${m.role}`}>
                {m.role === 'assistant' && <div className="barista-avatar">☕</div>}
                <div className="message-bubble">
                  {m.text}
                </div>
              </div>
            ))}
            {chatLoading && (
              <div className="chat-row chat-row--assistant">
                <div className="barista-avatar">☕</div>
                <div className="message-bubble typing-bubble">
                  <span /><span /><span />
                </div>
              </div>
            )}
            <div ref={msgEndRef} />
          </div>

          {placedOrderId && (
            <OrderTracker orderId={placedOrderId} customerName={customerName} />
          )}

          {/* Prompt suggestions */}
          <div className="prompt-suggestions">
            <span className="prompt-label">Quick asks:</span>
            {[
              "What's good today?",
              "Recommend a dairy-free iced drink",
              "How long is the espresso wait?",
              "I am Maya, order my usual"
            ].map(q => (
              <button key={q} className="quick-btn" onClick={() => sendChat(q)}>
                {q}
              </button>
            ))}
          </div>

          <div className="chat-composer">
            <textarea
              className="composer-textarea"
              rows={2}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              placeholder="Ask about roasts, notes, wait times, or place an order..."
            />
            <button
              className="send-btn"
              onClick={() => sendChat()}
              disabled={chatLoading || !input.trim()}
            >
              Send ➔
            </button>
          </div>
        </section>
      )}

      {/* ── 2. Menu Tab ── */}
      {tab === 'menu' && (
        <section>
          <div className="category-bar">
            {CATEGORIES.map(c => (
              <button
                key={c}
                className={`category-pill ${category === c ? 'category-pill--active' : ''}`}
                onClick={() => setCategory(c)}
              >
                {c}
              </button>
            ))}
          </div>

          <div className="menu-grid">
            {filtered.map(item => (
              <article key={item.id} className="roast-card">
                <div className="roast-emoji">{item.emoji || '☕'}</div>
                <div className="roast-body">
                  <div className="roast-title-row">
                    <h3 className="roast-name">{item.name}</h3>
                    <span className="roast-price">\${item.price.toFixed(2)}</span>
                  </div>
                  <p className="roast-description">{item.description}</p>
                  
                  {item.tags?.length > 0 && (
                    <div className="roast-tags">
                      {item.tags.map(t => (
                        <span key={t} className="tag-chip">{t}</span>
                      ))}
                    </div>
                  )}

                  <div className="roast-actions">
                    <span className="prep-time">⏱ ~{item.base_prep_minutes}m prep</span>
                    <button className="add-btn" onClick={() => addToCart(item)}>
                      + Add to Order
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>
      )}

      {/* ── 3. Cart & Order Tab ── */}
      {tab === 'order' && (
        <section className="cart-section">
          {cart.length === 0 ? (
            <div className="empty-cart-card">
              <span className="empty-emoji">🧺</span>
              <h3>Your café bag is empty</h3>
              <p>Explore our seasonal single-origin beans and handcrafted pastries.</p>
              <button className="browse-menu-btn" onClick={() => setTab('menu')}>
                Explore Roastery Menu ➔
              </button>
            </div>
          ) : (
            <div className="order-summary-card">
              <h2 className="summary-title">Your Handcrafted Order</h2>
              <div className="cart-items-list">
                {cart.map(x => (
                  <div key={x.id} className="cart-item-row">
                    <span className="item-icon">{x.emoji || '☕'}</span>
                    <div className="item-details">
                      <div className="item-title">{x.name}</div>
                      <div className="item-sub">\${x.price.toFixed(2)} each</div>
                    </div>
                    <span className="item-qty">Qty: {x.qty}</span>
                    <span className="item-line-total">\${(x.price * x.qty).toFixed(2)}</span>
                    <button className="remove-item-btn" onClick={() => removeFromCart(x.id)}>✕</button>
                  </div>
                ))}
              </div>

              <div className="cart-footer">
                <div className="total-display">
                  <span>Total (incl. artisan taxes):</span>
                  <strong>\${cartTotal.toFixed(2)}</strong>
                </div>
                <button
                  className="checkout-btn"
                  onClick={submitOrder}
                  disabled={orderLoading}
                >
                  {orderLoading ? 'Sending to Barista...' : '☕ Confirm & Submit Order'}
                </button>
              </div>
            </div>
          )}

          {placedOrderId && (
            <OrderTracker orderId={placedOrderId} customerName={customerName} />
          )}

          {/* Vibe Check Feedback Box */}
          <div className="vibe-check-card">
            <h3 className="vibe-title">✨ Café Vibe Check</h3>
            <p className="vibe-subtitle">How's the ambience, tunes, and roast today?</p>
            {fbSent ? (
              <div className="vibe-sent">
                🌿 Thank you! Your feedback grounds our barista team.
              </div>
            ) : (
              <div className="vibe-form">
                <div className="star-rating-row">
                  {[1, 2, 3, 4, 5].map(n => (
                    <button
                      key={n}
                      className={`star-btn ${n <= fbRating ? 'star-btn--active' : ''}`}
                      onClick={() => setFbRating(n)}
                    >
                      ★
                    </button>
                  ))}
                </div>

                <div className="mood-selection">
                  {MOOD_OPTIONS.map(m => (
                    <button
                      key={m}
                      className={`mood-pill ${fbMood === m ? 'mood-pill--active' : ''}`}
                      onClick={() => setFbMood(m)}
                    >
                      {m}
                    </button>
                  ))}
                </div>

                <textarea
                  className="vibe-textarea"
                  rows={2}
                  placeholder="Share a thought, playlist review, or barista shoutout..."
                  value={fbComment}
                  onChange={e => setFbComment(e.target.value)}
                />

                <button className="submit-vibe-btn" onClick={submitFeedback}>
                  Submit Vibe 🌿
                </button>
              </div>
            )}
          </div>
        </section>
      )}

      {/* ── 4. Wait Times & Best Visit Window ── */}
      {tab === 'wait' && (
        <section className="wait-section">
          {waitSummary ? (
            <div className="wait-summary-card">
              <div className="wait-hero">
                <div className="wait-stat-badge">
                  <span className="wait-minutes-big">{waitSummary.overall_wait_minutes ?? 4}</span>
                  <span className="wait-unit">min</span>
                  <span className="wait-desc">Estimated live wait</span>
                </div>
                <div className="best-window-box">
                  <div className="window-pill">🌟 Recommended Window</div>
                  <h3>{waitSummary.best_window_label || "11:00 AM – 1:00 PM"}</h3>
                  <p>{waitSummary.best_window_reason || "Optimal queue pacing and cozy seating available."}</p>
                </div>
              </div>

              {waitSummary.stations?.length > 0 && (
                <div className="stations-grid">
                  {waitSummary.stations.map(st => (
                    <div key={st.station} className="station-card">
                      <div className="station-header">
                        <span className="station-name">{st.label}</span>
                        <span className={`station-load station-load--${st.load_level}`}>
                          {st.load_level}
                        </span>
                      </div>
                      <div className="station-time">~{st.estimated_wait_minutes} min</div>
                      <div className="station-active">{st.active_items} items in queue</div>
                    </div>
                  ))}
                </div>
              )}

              {waitSummary.hourly_forecast?.length > 0 && (
                <div className="forecast-chart">
                  <h4>Daily Flow Forecast</h4>
                  <div className="forecast-bars">
                    {waitSummary.hourly_forecast.map(h => (
                      <WaitBar
                        key={h.hour}
                        hour={h.hour}
                        minutes={h.predicted_wait_minutes}
                        isBest={h.is_recommended}
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="loading-card">Fetching real-time queue pacing...</div>
          )}
        </section>
      )}
    </div>
  )
}
