const BASE = '/api'

const json = r => {
  if (!r.ok) throw new Error(`HTTP ${r.status}`)
  return r.json()
}

export const getMenu        = ()       => fetch(`${BASE}/menu`).then(json)
export const getOrders      = ()       => fetch(`${BASE}/orders`).then(json)
export const createOrder    = (body)   => fetch(`${BASE}/orders`, { method: 'POST',  headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(json)
export const updateOrderStatus = (id, status) => fetch(`${BASE}/orders/${id}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status }) }).then(json)
export const getWaitSummary = ()       => fetch(`${BASE}/wait-summary`).then(json)
export const getFeedback    = ()       => fetch(`${BASE}/feedback`).then(json)
export const addFeedback    = (body)   => fetch(`${BASE}/feedback`, { method: 'POST',  headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(json)
export const getRoomPulse   = ()       => fetch(`${BASE}/room-pulse`).then(json)
export const chat           = (body)   => fetch(`${BASE}/chat`,    { method: 'POST',  headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(json)
export const resetDemo      = ()       => fetch(`${BASE}/demo/reset`, { method: 'POST' }).then(json)
