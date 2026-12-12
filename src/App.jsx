import React from 'react';
import { AppProvider, useApp } from './context/AppContext';
import { LoginPage } from './components/auth/LoginPage';
import { AppShell } from './components/layout/AppShell';
import { HomeDashboard } from './components/market/HomeDashboard';
import { MarketPricesPage } from './components/market/MarketPricesPage';
import { ProfitAdvisorPage } from './components/market/ProfitAdvisorPage';
import { MarketplacePage } from './components/market/MarketplacePage';
import { SellProducePage } from './components/market/SellProducePage';
import { AuctionsPage } from './components/market/AuctionsPage';
import { OrdersPage } from './components/market/OrdersPage';
import { KisanVoiceAssistant } from './components/voice/KisanVoiceAssistant';
import { ProfileSettingsPage } from './components/profile/ProfileSettingsPage';

function MainRouter() {
  const { user, authLoading, activeTab } = useApp();

  if (authLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#F8FAF9] dark:bg-[#080D1A] text-sm font-bold">
        Loading Kisan Vigyaan + AgriMarket...
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  return (
    <AppShell>
      {activeTab === 'home' && <HomeDashboard />}
      {activeTab === 'prices' && <MarketPricesPage />}
      {activeTab === 'profit' && <ProfitAdvisorPage />}
      {activeTab === 'marketplace' && <MarketplacePage />}
      {activeTab === 'sell' && <SellProducePage />}
      {activeTab === 'auctions' && <AuctionsPage />}
      {activeTab === 'orders' && <OrdersPage />}
      {activeTab === 'voice' && <KisanVoiceAssistant />}
      {activeTab === 'profile' && <ProfileSettingsPage />}
    </AppShell>
  );
}

export default function App() {
  return (
    <AppProvider>
      <MainRouter />
    </AppProvider>
  );
}
