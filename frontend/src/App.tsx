import React, { useState } from 'react';
import Dashboard from './components/Dashboard';
import UploadScreen from './components/UploadScreen';
import ContractAnalysis from './components/ContractAnalysis';
import LiveMonitoring from './components/LiveMonitoring';
import BuyerAccountability from './components/BuyerAccountability';
import { SupplyIQDashboard } from './components/SupplyIQDashboard';
import { OrderProcessingScreen } from './components/OrderProcessingScreen';
import { PlanReviewScreen } from './components/PlanReviewScreen';
import { Home, FileText, Activity, Building2, Truck } from 'lucide-react';

type Screen = 'dashboard' | 'upload' | 'details' | 'buyers' | 'supplyiq' | 'supplyiq_processing' | 'supplyiq_review';

function App() {
  const [currentScreen, setCurrentScreen] = useState<Screen>('dashboard');
  const [selectedContractId, setSelectedContractId] = useState<string>('c1b2c3d4-0000-0000-0000-000000000003');
  const [selectedOrderId, setSelectedOrderId] = useState<string | null>(null);

  const handleUploadSubmit = (contractId: string) => {
    setSelectedContractId(contractId);
    setCurrentScreen('details');
  };

  const handleViewDetails = (contractId: string) => {
    setSelectedContractId(contractId);
    setCurrentScreen('details');
  };

  const handleOrderSelect = (orderId: string, status: string) => {
    setSelectedOrderId(orderId);
    if (status === 'AWAITING_APPROVAL' || status === 'EXECUTING') {
      setCurrentScreen('supplyiq_review');
    } else {
      setCurrentScreen('supplyiq_processing');
    }
  };

  const renderScreen = () => {
    switch (currentScreen) {
      case 'dashboard':
        return <Dashboard onUploadClick={() => setCurrentScreen('upload')} onViewDetails={handleViewDetails} />;
      case 'upload':
        return <UploadScreen onComplete={handleUploadSubmit} />;
      case 'details':
        return (
          <div className="pb-24 max-w-xl mx-auto w-full">
            <ContractAnalysis contractId={selectedContractId} />
            <div className="h-px bg-gray-200 my-4 mx-4"></div>
            <LiveMonitoring contractId={selectedContractId} />
          </div>
        );
      case 'buyers':
        return <BuyerAccountability />;
      case 'supplyiq':
        return <SupplyIQDashboard onOrderSelect={handleOrderSelect} />;
      case 'supplyiq_processing':
        return selectedOrderId ? <OrderProcessingScreen orderId={selectedOrderId} onProceed={() => setCurrentScreen('supplyiq_review')} /> : null;
      case 'supplyiq_review':
        return selectedOrderId ? <PlanReviewScreen orderId={selectedOrderId} onPlanApproved={() => setCurrentScreen('supplyiq')} /> : null;
      default:
        return <Dashboard onUploadClick={() => setCurrentScreen('upload')} onViewDetails={handleViewDetails} />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col font-sans">
      {/* Top Bar */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-20 shadow-sm px-4 py-3 flex items-center justify-between">
        <div className="font-extrabold text-[#111928] text-lg tracking-tight flex items-center gap-2">
          <div className="w-6 h-6 bg-[#1A56DB] rounded-md flex items-center justify-center">
            <div className="w-3 h-3 bg-white rotate-45"></div>
          </div>
          ProcureLink
        </div>
        <div className="w-8 h-8 rounded-full bg-gray-200 border border-gray-300"></div>
      </header>

      {/* Main Content Area */}
      <main className="flex-1 overflow-y-auto pb-20">
        {renderScreen()}
      </main>

      {/* Bottom Navigation */}
      <nav className="bg-white border-t border-gray-200 fixed bottom-0 w-full z-20 pb-safe">
        <div className="flex justify-around items-center h-16 max-w-md mx-auto">
          <button 
            onClick={() => setCurrentScreen('dashboard')} 
            className={`flex flex-col items-center justify-center w-full h-full space-y-1 ${currentScreen === 'dashboard' ? 'text-[#1A56DB]' : 'text-gray-500'}`}
          >
            <Home className="w-6 h-6" />
            <span className="text-[10px] font-medium">Dashboard</span>
          </button>
          
          <button 
            onClick={() => setCurrentScreen('upload')} 
            className={`flex flex-col items-center justify-center w-full h-full space-y-1 ${currentScreen === 'upload' ? 'text-[#1A56DB]' : 'text-gray-500'}`}
          >
            <FileText className="w-6 h-6" />
            <span className="text-[10px] font-medium">Contracts</span>
          </button>
          
          <button 
            onClick={() => setCurrentScreen('details')} 
            className={`flex flex-col items-center justify-center w-full h-full space-y-1 ${currentScreen === 'details' ? 'text-[#1A56DB]' : 'text-gray-500'}`}
          >
            <Activity className="w-6 h-6" />
            <span className="text-[10px] font-medium">Monitor</span>
          </button>

          <button 
            onClick={() => setCurrentScreen('buyers')} 
            className={`flex flex-col items-center justify-center w-full h-full space-y-1 ${currentScreen === 'buyers' ? 'text-[#1A56DB]' : 'text-gray-500'}`}
          >
            <Building2 className="w-6 h-6" />
            <span className="text-[10px] font-medium">Buyers</span>
          </button>
          
          <button 
            onClick={() => setCurrentScreen('supplyiq')} 
            className={`flex flex-col items-center justify-center w-full h-full space-y-1 ${currentScreen.startsWith('supplyiq') ? 'text-[#1A56DB]' : 'text-gray-500'}`}
          >
            <Truck className="w-6 h-6" />
            <span className="text-[10px] font-medium">SupplyIQ</span>
          </button>
        </div>
      </nav>
    </div>
  );
}

export default App;
