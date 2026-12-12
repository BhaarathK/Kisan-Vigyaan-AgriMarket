import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api, getStoredToken, setStoredToken } from '../services/api';

const AppContext = createContext(null);

export function AppProvider({ children }) {
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [activeTab, setActiveTabState] = useState('home');
  const [navHistory, setNavHistory] = useState(['home']);
  const [lang, setLangState] = useState(() => localStorage.getItem('km_lang') || 'en');
  const [theme, setThemeState] = useState(() => localStorage.getItem('km_theme') || 'light');
  const [cart, setCart] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem('km_cart') || '[]');
    } catch {
      return [];
    }
  });
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [isVoiceDrawerOpen, setIsVoiceDrawerOpen] = useState(false);
  const [voicePrefillListing, setVoicePrefillListing] = useState(null);
  const [voiceMarketCrop, setVoiceMarketCrop] = useState('');
  const [notifications, setNotifications] = useState([]);
  const [toast, setToast] = useState(null);

  const showToast = useCallback((message, type = 'success') => {
    setToast({ message, type, id: Date.now() });
    setTimeout(() => setToast(null), 3600);
  }, []);

  useEffect(() => {
    const root = document.documentElement;
    if (theme === 'dark') {
      root.classList.add('dark');
      document.body.classList.add('dark');
    } else {
      root.classList.remove('dark');
      document.body.classList.remove('dark');
    }
    localStorage.setItem('km_theme', theme);
  }, [theme]);

  useEffect(() => {
    localStorage.setItem('km_lang', lang);
  }, [lang]);

  useEffect(() => {
    localStorage.setItem('km_cart', JSON.stringify(cart));
  }, [cart]);

  const refreshNotifications = useCallback(async () => {
    if (!getStoredToken()) return;
    try {
      const list = await api.getNotifications();
      setNotifications(list);
    } catch {
      // ignore
    }
  }, []);

  const refreshMe = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setAuthLoading(false);
      return;
    }
    try {
      const me = await api.me();
      setUser(me);
      if (me?.preferences?.preferred_language && !localStorage.getItem('km_lang')) {
        setLangState(me.preferences.preferred_language);
      }
      refreshNotifications();
    } catch {
      setStoredToken('');
      setUser(null);
    } finally {
      setAuthLoading(false);
    }
  }, [refreshNotifications]);

  useEffect(() => {
    refreshMe();
  }, [refreshMe]);

  const navigateTo = useCallback((page) => {
    if (page === '__back__') {
      setNavHistory((prev) => {
        if (prev.length <= 1) {
          setActiveTabState('home');
          return ['home'];
        }
        const next = prev.slice(0, -1);
        setActiveTabState(next[next.length - 1]);
        return next;
      });
      return;
    }
    setActiveTabState(page);
    setNavHistory((prev) => (prev[prev.length - 1] === page ? prev : [...prev.slice(-15), page]));
  }, []);

  const login = async (identifier, password) => {
    const data = await api.login(identifier, password);
    setStoredToken(data.access_token);
    setUser(data.user);
    if (data.user?.preferences?.preferred_language) {
      setLangState(data.user.preferences.preferred_language);
    }
    refreshNotifications();
    return data.user;
  };

  const signup = async (payload) => {
    const data = await api.signup(payload);
    setStoredToken(data.access_token);
    setUser(data.user);
    if (payload.preferred_language) {
      setLangState(payload.preferred_language);
    }
    return data.user;
  };

  const logout = () => {
    setStoredToken('');
    setUser(null);
    setNotifications([]);
    setActiveTabState('home');
  };

  const setLang = async (newLang) => {
    setLangState(newLang);
    if (getStoredToken()) {
      try {
        const updated = await api.updatePreferences({ preferred_language: newLang });
        setUser(updated);
      } catch {
        // ignore
      }
    }
  };

  const toggleTheme = async () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setThemeState(next);
    if (getStoredToken()) {
      try {
        await api.updatePreferences({ theme: next });
      } catch {
        // ignore
      }
    }
  };

  const addToCart = (product, qty = 1) => {
    setCart((prev) => {
      const idx = prev.findIndex((i) => i.id === product.id);
      if (idx >= 0) {
        return prev.map((item, k) => (k === idx ? { ...item, quantity: item.quantity + qty } : item));
      }
      return [...prev, { ...product, quantity: qty }];
    });
    showToast(`Added ${product.name} to cart`);
  };

  const updateCartQty = (id, delta) => {
    setCart((prev) =>
      prev
        .map((item) => (item.id === id ? { ...item, quantity: item.quantity + delta } : item))
        .filter((item) => item.quantity > 0)
    );
  };

  const clearCart = () => setCart([]);

  return (
    <AppContext.Provider
      value={{
        user,
        setUser,
        authLoading,
        login,
        signup,
        logout,
        refreshMe,
        activeTab,
        setActiveTab: navigateTo,
        navigateTo,
        lang,
        setLang,
        theme,
        toggleTheme,
        cart,
        addToCart,
        updateCartQty,
        clearCart,
        isCartOpen,
        setIsCartOpen,
        isVoiceDrawerOpen,
        setIsVoiceDrawerOpen,
        voicePrefillListing,
        setVoicePrefillListing,
        voiceMarketCrop,
        setVoiceMarketCrop,
        notifications,
        refreshNotifications,
        toast,
        showToast,
      }}
    >
      {children}
    </AppContext.Provider>
  );
}

export function useApp() {
  return useContext(AppContext);
}
