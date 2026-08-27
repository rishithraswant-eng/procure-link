import { useEffect, useState } from 'react';
import { apiGet } from '../api/client';
import { ShieldCheck, Scale, Clock, FileWarning } from 'lucide-react';

export default function BuyerAccountability() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const res = await apiGet<any>('/buyers/L17110MH1973PLC019786/accountability');
        setData(res);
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

  if (!data) {
    return <div className="p-4 text-center">Failed to load accountability data</div>;
  }

  const honorPct = Math.round(data.honor_rate * 100);
  const honorColor = honorPct >= 80 ? '#057A55' : honorPct >= 50 ? '#B45309' : '#C81E1E';
  
  const honoredWidth = (data.claims_honored / data.total_claims) * 100;
  const disputedWidth = (data.claims_disputed / data.total_claims) * 100;

  return (
    <div className="p-4 space-y-6 max-w-xl mx-auto w-full">
      <div className="mb-6">
        <h2 className="text-xl font-bold text-[#111928]">{data.buyer_name}</h2>
        <p className="text-sm text-gray-500 font-mono mt-1">CIN: {data.buyer_cin}</p>
      </div>
      
      {/* Honor Rate Display */}
      <div className="bg-white border border-gray-200 rounded-xl p-8 shadow-sm text-center">
        <ShieldCheck className="w-12 h-12 mx-auto mb-4" style={{ color: honorColor }} />
        <p className="text-xs font-bold text-gray-500 uppercase tracking-widest mb-2">PVC Honor Rate</p>
        <p className="text-5xl font-black" style={{ color: honorColor }}>{honorPct}%</p>
      </div>

      {/* Visual Bar */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-bold text-[#111928] mb-4">Claim Outcomes</h3>
        <div className="w-full h-4 rounded-full flex overflow-hidden mb-3">
          <div style={{ width: `${honoredWidth}%`, backgroundColor: '#057A55' }} title="Honored" />
          <div style={{ width: `${disputedWidth}%`, backgroundColor: '#C81E1E' }} title="Disputed" />
          <div style={{ flex: 1, backgroundColor: '#E5E7EB' }} title="Pending/Timeout" />
        </div>
        <div className="flex justify-between text-xs font-medium">
          <div className="flex items-center gap-1 text-[#057A55]">
            <div className="w-2 h-2 rounded-full bg-[#057A55]"></div>
            Honored ({data.claims_honored})
          </div>
          <div className="flex items-center gap-1 text-[#C81E1E]">
            <div className="w-2 h-2 rounded-full bg-[#C81E1E]"></div>
            Disputed ({data.claims_disputed})
          </div>
        </div>
      </div>

      {/* Stats Row */}
      <div className="grid grid-cols-2 gap-3">
        <div className="bg-[#F3F4F6] p-4 rounded-xl flex items-center gap-3 border border-gray-200">
          <Scale className="w-8 h-8 text-[#1A56DB] shrink-0" />
          <div>
            <p className="text-[10px] text-gray-500 font-bold uppercase">Total Claims</p>
            <p className="text-xl font-bold text-[#111928]">{data.total_claims}</p>
          </div>
        </div>
        <div className="bg-[#F3F4F6] p-4 rounded-xl flex items-center gap-3 border border-gray-200">
          <Clock className="w-8 h-8 text-[#B45309] shrink-0" />
          <div>
            <p className="text-[10px] text-gray-500 font-bold uppercase">Avg Resolution</p>
            <p className="text-xl font-bold text-[#111928]">{data.avg_resolution_days}d</p>
          </div>
        </div>
      </div>

      <div className="text-center mt-6">
        <div className="inline-flex items-center gap-2 text-xs text-gray-500 bg-gray-100 px-3 py-1.5 rounded-full">
          <FileWarning className="w-4 h-4" />
          Based on {data.total_claims} verified claims across all ProcureLink suppliers
        </div>
      </div>
    </div>
  );
}
