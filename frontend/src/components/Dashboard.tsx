import { useEffect, useState } from 'react';
import { apiGet } from '../api/client';
import { formatINR } from '../lib/utils';
import { AlertCircle, UploadCloud } from 'lucide-react';

interface DashboardData {
  total_entitlement_inr: number;
  active_breaches: any[];
  urgent_notices: any[];
}

interface Contract {
  id: string;
  buyer_company_name: string;
  commodity_index: string;
  fairness_score_total: number;
  monitoring_active: boolean;
  extraction_status: string;
}

interface ContractWithLive extends Contract {
  liveData?: any;
}

export default function Dashboard({ onUploadClick, onViewDetails }: { onUploadClick: () => void, onViewDetails: (id: string) => void }) {
  const [dashData, setDashData] = useState<DashboardData | null>(null);
  const [contracts, setContracts] = useState<ContractWithLive[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const [dashRes, contractsRes] = await Promise.all([
          apiGet<DashboardData>('/monitoring/dashboard'),
          apiGet<{contracts: Contract[]}>('/contracts')
        ]);
        setDashData(dashRes);
        
        // Fetch live data for active contracts
        const activeContracts = contractsRes.contracts.filter(c => c.monitoring_active);
        const livePromises = activeContracts.map(c => 
          apiGet<any>(`/monitoring/${c.id}/live`).catch(() => null)
        );
        const liveResults = await Promise.all(livePromises);
        
        const merged = contractsRes.contracts.map(c => {
          if (!c.monitoring_active) return c;
          const liveData = liveResults.find(l => l && l.contract_id === c.id);
          return { ...c, liveData };
        });
        
        setContracts(merged);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  if (loading) {
    return <div className="p-4 flex justify-center mt-20"><div className="w-8 h-8 border-4 border-[#1A56DB] border-t-transparent rounded-full animate-spin"></div></div>;
  }

  const claimNowBreaches = dashData?.active_breaches.filter(b => b.recommendation === 'CLAIM_NOW') || [];
  const claimNowBanner = claimNowBreaches.length > 0 ? claimNowBreaches[0] : null;

  return (
    <div className="pb-20 max-w-3xl mx-auto w-full">
      {/* Banner */}
      {claimNowBanner && (
        <div className="bg-[#C81E1E] text-white p-3 flex items-start gap-2 mb-4 sticky top-0 z-10 shadow-sm">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div className="text-sm font-medium leading-tight">
            🔴 File your claim now — {formatINR(claimNowBanner.entitlement)} entitlement | Action required
          </div>
        </div>
      )}

      <div className="p-4 space-y-6">
        <h1 className="text-xl font-bold text-[#111928]">Overview</h1>
        
        {/* Stat Cards 2x2 */}
        <div className="grid grid-cols-2 gap-3">
          <div className="bg-[#F3F4F6] p-4 rounded-xl flex flex-col justify-center">
            <p className="text-xs text-[#111928] font-medium mb-1 uppercase tracking-wide">Total Entitlement</p>
            <p className="text-2xl font-bold text-[#1A56DB]">{formatINR(dashData?.total_entitlement_inr)}</p>
          </div>
          <div className="bg-[#F3F4F6] p-4 rounded-xl flex flex-col justify-center">
            <p className="text-xs text-[#111928] font-medium mb-1 uppercase tracking-wide">Active Breaches</p>
            <p className="text-2xl font-bold text-[#111928]">{dashData?.active_breaches.length || 0}</p>
          </div>
          <div className="bg-[#F3F4F6] p-4 rounded-xl flex flex-col justify-center">
            <p className="text-xs text-[#111928] font-medium mb-1 uppercase tracking-wide">Contracts Monitored</p>
            <p className="text-2xl font-bold text-[#111928]">{contracts.filter(c => c.monitoring_active).length}</p>
          </div>
          <div className="bg-[#F3F4F6] p-4 rounded-xl flex flex-col justify-center">
            <p className="text-xs text-[#111928] font-medium mb-1 uppercase tracking-wide">Buyer Honor Rate</p>
            <p className="text-2xl font-bold text-[#057A55]">82%</p>
          </div>
        </div>

        <h2 className="text-lg font-bold text-[#111928] mt-2">Active Contracts</h2>

        {contracts.length === 0 ? (
          <div className="bg-white border border-gray-200 rounded-xl p-8 text-center shadow-sm">
            <UploadCloud className="w-12 h-12 text-[#1A56DB] mx-auto mb-3" />
            <h3 className="font-bold text-[#111928] mb-1">No contracts yet</h3>
            <p className="text-sm text-gray-500 mb-4">Upload a supply contract to begin monitoring price fluctuations.</p>
            <button onClick={onUploadClick} className="bg-[#1A56DB] text-white px-5 py-2.5 rounded-lg text-sm font-medium w-full min-h-[48px]">
              Upload your first contract
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            {contracts.map(contract => {
              const live = contract.liveData;
              let statusPill = <span className="bg-gray-200 text-gray-800 text-[10px] font-bold px-2 py-0.5 rounded-full uppercase">HOLD</span>;
              
              if (live) {
                if (live.claim_window_recommendation === 'CLAIM_NOW') {
                  statusPill = <span className="bg-[#C81E1E] text-white text-[10px] font-bold px-2 py-0.5 rounded-full uppercase">CLAIM NOW</span>;
                } else if (live.breach_active) {
                  statusPill = <span className="bg-[#B45309] text-white text-[10px] font-bold px-2 py-0.5 rounded-full uppercase">MONITOR</span>;
                } else {
                  statusPill = <span className="bg-[#057A55] text-white text-[10px] font-bold px-2 py-0.5 rounded-full uppercase">SAFE</span>;
                }
              } else if (contract.extraction_status === 'PENDING') {
                statusPill = <span className="bg-blue-100 text-[#1A56DB] text-[10px] font-bold px-2 py-0.5 rounded-full uppercase">PROCESSING</span>;
              }

              return (
                <div key={contract.id} className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
                  <div className="flex justify-between items-start mb-2">
                    <div>
                      <h3 className="font-bold text-[#111928] text-sm">{contract.buyer_company_name}</h3>
                      <p className="text-xs text-gray-500">{contract.commodity_index || 'Processing...'}</p>
                    </div>
                    {statusPill}
                  </div>
                  
                  {live && (
                    <div className="mt-3 flex justify-between items-end">
                      <div>
                        <p className="text-[10px] uppercase font-bold text-gray-500">Current Price vs Threshold</p>
                        <p className="text-sm font-medium text-[#111928] mt-0.5">
                          {formatINR(live.current_price)} / {formatINR(live.threshold_price)}
                        </p>
                      </div>
                      <div className="text-right">
                        <p className="text-[10px] uppercase font-bold text-gray-500">Entitlement</p>
                        <p className={`text-sm font-bold ${live.accumulated_entitlement_inr > 0 ? 'text-[#1A56DB]' : 'text-[#111928]'} mt-0.5`}>
                          {formatINR(live.accumulated_entitlement_inr)}
                        </p>
                      </div>
                    </div>
                  )}

                  <button 
                    onClick={() => onViewDetails(contract.id)}
                    className="mt-4 w-full border border-gray-300 text-[#111928] font-medium text-sm py-2 rounded-lg min-h-[48px] hover:bg-gray-50 transition-colors"
                  >
                    View Details
                  </button>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
