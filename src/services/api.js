const TOKEN_KEY = 'km_auth_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY) || '';
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const resp = await fetch(path, {
    ...options,
    headers,
  });

  const isJson = (resp.headers.get('content-type') || '').includes('application/json');
  const data = isJson ? await resp.json() : await resp.text();

  if (!resp.ok) {
    const msg = typeof data === 'object' ? (data.detail || data.error || JSON.stringify(data)) : String(data);
    throw new Error(msg || `Request failed (${resp.status})`);
  }
  return data;
}

export const api = {
  health: () => apiRequest('/api/health'),
  demoAccounts: () => apiRequest('/api/auth/demo-accounts'),
  login: (identifier, password) =>
    apiRequest('/api/auth/login', { method: 'POST', body: JSON.stringify({ identifier, password }) }),
  signup: (payload) =>
    apiRequest('/api/auth/signup', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => apiRequest('/api/auth/me'),
  updateProfile: (payload) =>
    apiRequest('/api/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  updatePreferences: (payload) =>
    apiRequest('/api/preferences', { method: 'PUT', body: JSON.stringify(payload) }),

  uploadImage: (file) => {
    const fd = new FormData();
    fd.append('file', file);
    return apiRequest('/api/uploads/image', { method: 'POST', body: fd });
  },

  getMarkets: () => apiRequest('/api/markets'),
  getMarketPrices: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.append(k, String(v));
    });
    const q = qs.toString();
    return apiRequest(`/api/market-prices${q ? `?${q}` : ''}`);
  },
  getPriceTrends: (crop, period = 'daily', marketId = null) => {
    const qs = new URLSearchParams({ crop, period });
    if (marketId) qs.append('market_id', String(marketId));
    return apiRequest(`/api/market-prices/trends?${qs.toString()}`);
  },
  recommendProfit: (payload) =>
    apiRequest('/api/profit/recommend', { method: 'POST', body: JSON.stringify(payload) }),

  getListings: (params = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.append(k, String(v));
    });
    const q = qs.toString();
    return apiRequest(`/api/listings${q ? `?${q}` : ''}`);
  },
  createListing: (payload) =>
    apiRequest('/api/listings', { method: 'POST', body: JSON.stringify(payload) }),
  updateListing: (id, payload) =>
    apiRequest(`/api/listings/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteListing: (id) =>
    apiRequest(`/api/listings/${id}`, { method: 'DELETE' }),

  getBuyers: (crop = '') =>
    apiRequest(`/api/buyers${crop ? `?crop=${encodeURIComponent(crop)}` : ''}`),
  getEnquiries: (listingId) => apiRequest(`/api/listings/${listingId}/enquiries`),
  sendEnquiry: (listingId, payload) =>
    apiRequest(`/api/listings/${listingId}/enquiries`, { method: 'POST', body: JSON.stringify(payload) }),
  replyEnquiry: (enquiryId, reply_message) =>
    apiRequest(`/api/enquiries/${enquiryId}/reply`, { method: 'POST', body: JSON.stringify({ reply_message }) }),

  getAuctions: () => apiRequest('/api/auctions'),
  placeBid: (listingId, payload) =>
    apiRequest(`/api/listings/${listingId}/bids`, { method: 'POST', body: JSON.stringify(payload) }),
  decideBid: (bidId, action, confirmed = false) =>
    apiRequest(`/api/bids/${bidId}/decision`, { method: 'POST', body: JSON.stringify({ action, confirmed }) }),

  getCollectives: (crop = '') =>
    apiRequest(`/api/collectives${crop ? `?crop=${encodeURIComponent(crop)}` : ''}`),
  createCollective: (payload) =>
    apiRequest('/api/collectives', { method: 'POST', body: JSON.stringify(payload) }),
  joinCollective: (id, payload) =>
    apiRequest(`/api/collectives/${id}/join`, { method: 'POST', body: JSON.stringify(payload) }),

  getInventory: (category = 'all', q = '') => {
    const qs = new URLSearchParams();
    if (category && category !== 'all') qs.append('category', category);
    if (q) qs.append('q', q);
    const s = qs.toString();
    return apiRequest(`/api/inventory${s ? `?${s}` : ''}`);
  },

  getOrders: () => apiRequest('/api/orders'),
  createOrder: (payload) =>
    apiRequest('/api/orders', { method: 'POST', body: JSON.stringify(payload) }),
  updateOrderStatus: (id, status, confirmed = true) =>
    apiRequest(`/api/orders/${id}/status`, { method: 'PUT', body: JSON.stringify({ status, confirmed }) }),

  getNotifications: () => apiRequest('/api/notifications'),
  markNotificationsRead: () => apiRequest('/api/notifications/read-all', { method: 'POST' }),

  transcribeVoice: (blob, language) => {
    const fd = new FormData();
    fd.append('file', blob, 'voice.webm');
    if (language) fd.append('language', language);
    return apiRequest('/api/voice/transcribe', { method: 'POST', body: fd });
  },
  sendVoiceCommand: (transcript, language, current_page, context_data = {}) =>
    apiRequest('/api/voice/command', {
      method: 'POST',
      body: JSON.stringify({ transcript, language, current_page, context_data }),
    }),
  getVoiceHistory: () => apiRequest('/api/voice/history'),
};
