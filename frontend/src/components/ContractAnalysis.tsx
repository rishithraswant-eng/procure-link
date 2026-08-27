import { useEffect, useState } from 'react';
import { apiGet } from '../api/client';
import { FileText, Download } from 'lucide-react';

export default function ContractAnalysis({ contractId }: { contractId: string }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchAnalysis() {
      try {
        const res = await apiGet<any>(`/contracts/${contractId}/analysis`);
        setData(res);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }
    fetchAnalysis();
  }, [contractId]);

  if (loading) {
    return <div className="p-4 flex justify-center mt-20"><div className="w-8 h-8 border-4 border-[#1A56DB] border-t-transparent rounded-full animate-spin"></div></div>;
  }

  if (!data || data.extraction_status !== 'COMPLETE') {
    return (
      <div className="p-6 text-center mt-10">
        <div className="w-8 h-8 border-4 border-[#1A56DB] border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
        <h2 className="text-lg font-bold text-[#111928]">Processing Contract</h2>
        <p className="text-sm text-gray-500 mt-2">Extracting PVC clauses and calculating fairness score...</p>
      </div>
    );
  }

  const score = data.fairness_score_total || 0;
  const scoreColor = score < 10 ? '#C81E1E' : score <= 17 ? '#B45309' : '#057A55';
  const percentage = (score / 25) * 100;
  
  const radius = 36;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (percentage / 100) * circumference;

  const breakdown = data.fairness_breakdown || {};
  const dimensions = [
    { key: 'index_specificity', label: 'Index Specificity' },
    { key: 'adjustment_frequency', label: 'Adjustment Frequency' },
    { key: 'cap_structure', label: 'Cap Structure' },
    { key: 'notice_period', label: 'Notice Period' },
    { key: 'dispute_resolution', label: 'Dispute Resolution' },
  ];

  return (
    <div className="p-4 space-y-6">
      <h2 className="text-xl font-bold text-[#111928] mb-4">Contract Analysis</h2>
      
      {/* Score Ring */}
      <div className="bg-white border border-gray-200 rounded-xl p-6 shadow-sm flex flex-col items-center justify-center">
        <p className="text-sm font-bold text-gray-500 uppercase tracking-wide mb-4">Overall Fairness Score</p>
        <div className="relative w-32 h-32 flex items-center justify-center">
          <svg className="w-full h-full transform -rotate-90">
            <circle cx="64" cy="64" r={radius} stroke="#F3F4F6" strokeWidth="8" fill="transparent" />
            <circle 
              cx="64" cy="64" r={radius} 
              stroke={scoreColor} strokeWidth="8" fill="transparent" 
              strokeDasharray={circumference} strokeDashoffset={strokeDashoffset} 
              strokeLinecap="round" 
              className="transition-all duration-1000 ease-out"
            />
          </svg>
          <div className="absolute flex flex-col items-center">
            <span className="text-3xl font-bold" style={{ color: scoreColor }}>{score.toFixed(1)}</span>
            <span className="text-xs text-gray-400">/ 25</span>
          </div>
        </div>
      </div>

      {/* Dimensions */}
      <div className="space-y-4">
        <h3 className="font-bold text-[#111928]">Fairness Breakdown</h3>
        {dimensions.map(dim => {
          const detail = breakdown[dim.key];
          if (!detail) return null;
          const dimScore = detail.score;
          const dimColor = dimScore <= 2 ? '#C81E1E' : dimScore <= 3 ? '#B45309' : '#057A55';
          const widthPct = (dimScore / 5) * 100;
          
          return (
            <div key={dim.key} className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
              <div className="flex justify-between items-center mb-2">
                <span className="font-semibold text-sm text-[#111928]">{dim.label}</span>
                <span className="font-bold text-sm" style={{ color: dimColor }}>{dimScore}/5</span>
              </div>
              <div className="w-full bg-gray-200 rounded-full h-2 mb-3">
                <div className="h-2 rounded-full" style={{ width: `${widthPct}%`, backgroundColor: dimColor }}></div>
              </div>
              <p className="text-xs text-gray-600 leading-relaxed mb-2">{detail.explanation}</p>
              
              {detail.redline_text && (
                <div className="mt-3 bg-[#FDF2F2] border-l-4 border-[#C81E1E] p-3 rounded-r-md">
                  <p className="text-[10px] font-bold text-[#C81E1E] uppercase mb-1">Suggested Redline</p>
                  <p className="text-xs text-gray-800 italic">"{detail.redline_text}"</p>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Negotiation Brief */}
      {data.negotiation_brief_pdf_path && (
        <div className="bg-[#1A56DB]/5 border border-[#1A56DB]/20 rounded-xl p-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <FileText className="text-[#1A56DB] w-6 h-6" />
            <div>
              <p className="text-sm font-bold text-[#111928]">Negotiation Brief</p>
              <p className="text-xs text-gray-500">PDF ready for download</p>
            </div>
          </div>
          <button className="bg-[#1A56DB] text-white p-2 rounded-lg">
            <Download className="w-4 h-4" />
          </button>
        </div>
      )}
    </div>
  );
}
