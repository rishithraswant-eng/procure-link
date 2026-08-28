import { useEffect, useState } from 'react';
import { apiGet, apiPost } from '../api/client';
import { formatINR } from '../lib/utils';
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import { Clock, TrendingUp, AlertTriangle } from 'lucide-react';

export default function LiveMonitoring({ contractId }: { contractId: string }) {
  const [liveData, setLiveData] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [claimFiled, setClaimFiled] = useState(false);
  const [filing, setFiling] = useState(false);
  const [callInitiated, setCallInitiated] = useState(false);

  const handleVoiceActivate = async () => {
    try {
      const result = await apiPost<any>('/claims/voice-activate', {
        breach_event_id: 'd1b2c3d4-0000-0000-0000-000000000004',
        mobile: '+919876543210',
        language: 'hi',
        current_price: liveData.current_price,
        claim_amount: liveData.accumulated_entitlement_inr,
        supplier_name: 'Rajesh',
        buyer_name: 'Tata Motors'
      });
      setCallInitiated(true);
      console.log('Voice call result:', result);
    } catch (err) {
      console.error(err);
    }
  };

  const handleFileClaim = async () => {
    setFiling(true);
    try {
      await apiPost('/claims/initiate', {
        breach_event_id: 'd1b2c3d4-0000-0000-0000-000000000004',
        activation_method: 'DASHBOARD'
      });
      setClaimFiled(true);
    } catch (err) {
      console.error(err);
      alert('Claim filing failed');
    } finally {
      setFiling(false);
    }
  };

  useEffect(() => {
    async function fetchData() {
      try {
        const live = await apiGet<any>(`/monitoring/${contractId}/live`);
        setLiveData(live);
        
        if (live.commodity) {
          const hist = await apiGet<any>(`/commodity/${live.commodity}/price-history?days=90`);
          setHistory(hist.data || []);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [contractId]);

  if (loading) {
    return <div className="p-4 flex justify-center mt-20"><div className="w-8 h-8 border-4 border-[#1A56DB] border-t-transparent rounded-full animate-spin"></div></div>;
  }

  if (!liveData) {
    return <div className="p-4 text-center">Failed to load monitoring data</div>;
  }

  const chartData = history.map(h => ({
    date: new Date(h.timestamp).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' }),
    price: h.price
  }));

  const isUrgent = liveData.days_to_notice_expiry != null && liveData.days_to_notice_expiry <= 3;
  const showClaimNow = liveData.claim_window_recommendation === 'CLAIM_NOW';

  return (
    <div className="p-4 space-y-6">
      <h2 className="text-xl font-bold text-[#111928] mb-2">Live Monitoring</h2>
      
      {/* Entitlement Counter */}
      <div className="bg-[#F3F4F6] rounded-xl p-6 text-center border border-gray-200 shadow-inner">
        <p className="text-xs uppercase font-bold text-gray-500 mb-1">Accumulated Entitlement</p>
        <p className="text-4xl font-black text-[#1A56DB] tracking-tight">{formatINR(liveData.accumulated_entitlement_inr)}</p>
        {liveData.claim_augmentation_inr > 0 && (
          <div className="mt-3 inline-flex items-center gap-1.5 bg-green-100 text-green-700 px-3 py-1 rounded-full text-xs font-bold border border-green-200 shadow-sm">
            <span className="animate-pulse">✨</span> Augmented by SupplyIQ: +{formatINR(liveData.claim_augmentation_inr)}
          </div>
        )}
      </div>

      {/* Chart */}
      <div className="bg-white rounded-xl border border-gray-200 p-4 shadow-sm">
        <div className="flex justify-between items-center mb-4">
          <h3 className="font-bold text-sm text-[#111928]">90-Day Price Trend</h3>
          <span className="text-xs font-semibold px-2 py-1 bg-gray-100 rounded text-gray-600">{liveData.commodity}</span>
        </div>
        <div className="h-64 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={chartData} margin={{ top: 5, right: 5, left: -20, bottom: 0 }}>
              <XAxis dataKey="date" tick={{fontSize: 10, fill: '#6B7280'}} minTickGap={20} />
              <YAxis tick={{fontSize: 10, fill: '#6B7280'}} domain={['auto', 'auto']} tickFormatter={(val) => `₹${val/1000}k`} />
              <Tooltip 
                contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)' }}
                formatter={(value: any) => [formatINR(value), 'Price']}
              />
              <ReferenceLine y={liveData.threshold_price} stroke="#C81E1E" strokeDasharray="3 3" label={{ position: 'top', value: 'Threshold', fill: '#C81E1E', fontSize: 10 }} />
              <Line type="monotone" dataKey="price" stroke="#1A56DB" strokeWidth={2} dot={false} activeDot={{ r: 6, fill: '#1A56DB' }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-4 flex justify-between text-xs font-medium border-t border-gray-100 pt-3">
          <div className="text-center">
            <span className="text-gray-500 block">Current Price</span>
            <span className="text-[#111928] font-bold">{formatINR(liveData.current_price)}</span>
          </div>
          <div className="text-center border-l border-r border-gray-100 px-4">
            <span className="text-gray-500 block">Threshold</span>
            <span className="text-[#C81E1E] font-bold">{formatINR(liveData.threshold_price)}</span>
          </div>
          <div className="text-center">
            <span className="text-gray-500 block">Base Price</span>
            <span className="text-gray-600 font-bold">{formatINR(liveData.baseline_price)}</span>
          </div>
        </div>
      </div>

      {/* LNN Forecast Panel */}
      {liveData.lnn_forecast && (
        <div className="bg-[#111928] text-white rounded-xl p-5 shadow-lg relative overflow-hidden">
          <div className="absolute top-0 right-0 w-24 h-24 bg-gradient-to-br from-[#1A56DB]/30 to-transparent rounded-bl-full"></div>
          <div className="flex items-center gap-2 mb-4 relative z-10">
            <TrendingUp className="w-5 h-5 text-[#1A56DB]" />
            <h3 className="font-bold text-sm">LNN Market Forecast</h3>
          </div>
          <div className="grid grid-cols-2 gap-4 relative z-10">
            <div>
              <p className="text-[10px] uppercase text-gray-400 font-semibold mb-1">30-Day Outlook (p50)</p>
              <p className="text-xl font-bold">{formatINR(liveData.lnn_forecast.p50_30d)}</p>
            </div>
            <div>
              <p className="text-[10px] uppercase text-gray-400 font-semibold mb-1">Sustained Breach Prob.</p>
              <p className="text-xl font-bold text-[#38A169]">{(liveData.lnn_sustained_prob * 100).toFixed(1)}%</p>
            </div>
          </div>
        </div>
      )}

      {/* Notice Countdown & Action */}
      <div className="space-y-3">
        {liveData.days_to_notice_expiry != null && (
          <div className={`flex items-center gap-3 p-3 rounded-lg border ${isUrgent ? 'bg-[#FFF5F5] border-[#FEB2B2] text-[#C81E1E]' : 'bg-gray-50 border-gray-200 text-gray-600'}`}>
            <Clock className={`w-5 h-5 ${isUrgent ? 'animate-pulse' : ''}`} />
            <span className="font-bold text-sm">
              ⏱ {liveData.days_to_notice_expiry} days left to file notice
            </span>
          </div>
        )}

        {showClaimNow && !claimFiled && (
          <button
            onClick={handleFileClaim}
            disabled={filing}
            className="w-full bg-[#C81E1E] text-white font-bold py-3.5 rounded-lg flex items-center justify-center gap-2 shadow-md hover:bg-red-800 transition-colors disabled:opacity-60"
          >
            {filing ? <div className="w-5 h-5 border-2 border-white border-t-transparent rounded-full animate-spin"/> : <AlertTriangle className="w-5 h-5" />}
            {filing ? 'Filing Claim...' : 'File Claim Now →'}
          </button>
        )}
        {claimFiled && (
          <div className="w-full bg-[#057A55] text-white font-bold py-3.5 rounded-lg flex items-center justify-center gap-2">
            ✓ Claim Filed — Documents sent to buyer
          </div>
        )}
        {showClaimNow && !callInitiated && (
          <button
            onClick={handleVoiceActivate}
            className="w-full border-2 border-[#1A56DB] text-[#1A56DB] font-bold py-3 rounded-lg flex items-center justify-center gap-2 hover:bg-blue-50 transition-colors"
          >
            📞 Activate Voice Call (Hindi)
          </button>
        )}
        {callInitiated && (
          <div className="w-full bg-blue-50 border border-[#1A56DB] text-[#1A56DB] font-bold py-3 rounded-lg text-center text-sm">
            📞 Voice call initiated — Rajesh will receive call in Hindi
          </div>
        )}
      </div>
    </div>
  );
}
