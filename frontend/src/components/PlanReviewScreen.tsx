import React, { useEffect, useState } from 'react';
import { supabase } from "../lib/supabase";
import { CheckCircle2, AlertCircle, TrendingDown, Clock, MapPin, Truck, PhoneCall, Loader2 } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: (string | undefined | null | false)[]) {
  return twMerge(clsx(inputs));
}

interface Plan {
  id: string;
  rank: number;
  total_cost_inr: number;
  total_lead_time_days: number;
  can_meet_deadline: boolean;
  confidence_score: number;
  agent_explanation: string;
  sources_json: any[];
  status: string;
}

export const PlanReviewScreen: React.FC<{
  orderId: string;
  onPlanApproved: () => void;
}> = ({ orderId, onPlanApproved }) => {
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [calling, setCalling] = useState(false);
  const [approvedPlan, setApprovedPlan] = useState<string | null>(null);

  useEffect(() => {
    const fetchPlans = async () => {
      const { data } = await supabase.from('fulfilment_plans').select('*').eq('order_id', orderId).order('rank', { ascending: true });
      if (data) {
        setPlans(data);
        const approved = data.find(p => p.status === 'APPROVED' || p.status === 'EXECUTING');
        if (approved) setApprovedPlan(approved.id);
      }
      setLoading(false);
    };

    fetchPlans();
    
    const channel = supabase.channel(`plan-updates-${orderId}`)
      .on('postgres_changes', { event: 'UPDATE', schema: 'public', table: 'fulfilment_plans', filter: `order_id=eq.${orderId}` }, (payload) => {
        if (payload.new.status === 'APPROVED' || payload.new.status === 'EXECUTING') {
          setApprovedPlan(payload.new.id);
          setTimeout(onPlanApproved, 2000);
        }
      })
      .subscribe();

    return () => { supabase.removeChannel(channel); };
  }, [orderId, onPlanApproved]);

  const handleApprove = async (planId: string) => {
    setApprovedPlan(planId);
    await fetch(`http://localhost:8000/api/v1/supplyiq/plans/${planId}/approve`, { method: 'POST' });
    onPlanApproved();
  };

  const handleVoiceCall = async (planId: string) => {
    setCalling(true);
    try {
      await fetch(`http://localhost:8000/api/v1/supplyiq/plans/${planId}/voice-call?supplier_mobile=%2B17372508034`, { method: 'POST' });
      // The backend will simulate or make the call. The realtime channel will pick up the approval if they say yes.
    } catch (err) {
      console.error(err);
    }
    setTimeout(() => setCalling(false), 2000); // just reset button state
  };

  if (loading) return <div className="p-8 text-center text-gray-500 animate-pulse">Loading Plans...</div>;

  return (
    <div className="p-4 sm:p-6 max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Review Fulfilment Plans</h1>
        <p className="text-gray-500">Agent has generated optimized plans for this order.</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        {plans.map((plan) => (
          <div 
            key={plan.id}
            className={cn(
              "relative rounded-2xl border-2 p-6 transition-all",
              plan.rank === 1 ? "border-blue-500 bg-blue-50/20 shadow-xl shadow-blue-500/10" : "border-gray-200 bg-white hover:border-blue-300"
            )}
          >
            {plan.rank === 1 && (
              <div className="absolute -top-3 left-6 bg-blue-600 text-white text-xs font-bold px-3 py-1 rounded-full flex items-center gap-1 shadow-md">
                <CheckCircle2 className="w-4 h-4" /> Recommended
              </div>
            )}

            <div className="mt-2 space-y-4">
              <div className="flex justify-between items-start">
                <div>
                  <div className="text-3xl font-black text-gray-900">₹{plan.total_cost_inr.toLocaleString()}</div>
                  <div className="text-sm font-medium text-gray-500 flex items-center gap-1 mt-1">
                    <Clock className="w-4 h-4" /> {plan.total_lead_time_days} days to deliver
                  </div>
                </div>
                {plan.can_meet_deadline ? (
                  <span className="text-green-700 bg-green-50 px-2 py-1 rounded text-xs font-bold border border-green-200">Meets Deadline</span>
                ) : (
                  <span className="text-red-700 bg-red-50 px-2 py-1 rounded text-xs font-bold border border-red-200">Misses Deadline</span>
                )}
              </div>

              <div className="p-3 bg-white/60 rounded-lg border border-gray-100 text-sm text-gray-700 font-medium">
                {plan.agent_explanation}
              </div>

              <div className="space-y-2">
                <div className="text-xs font-bold text-gray-400 uppercase tracking-wider">Sources</div>
                {plan.sources_json.map((src, i) => (
                  <div key={i} className="flex items-center justify-between text-sm bg-white p-2 rounded border border-gray-100">
                    <div className="flex items-center gap-2">
                      {src.source_type === 'WAREHOUSE' ? <MapPin className="w-4 h-4 text-blue-500" /> : <Truck className="w-4 h-4 text-purple-500" />}
                      <span className="font-semibold text-gray-800">{src.source_name}</span>
                    </div>
                    <div className="font-mono text-gray-600">{src.quantity} units</div>
                  </div>
                ))}
              </div>

              <div className="pt-4 flex gap-3">
                <button 
                  disabled={!!approvedPlan}
                  onClick={() => handleApprove(plan.id)}
                  className={cn(
                    "flex-1 py-2.5 rounded-lg font-bold transition-all",
                    approvedPlan === plan.id ? "bg-green-500 text-white" :
                    approvedPlan ? "bg-gray-100 text-gray-400" :
                    plan.rank === 1 ? "bg-blue-600 text-white hover:bg-blue-700 shadow-md shadow-blue-600/20" : "bg-gray-900 text-white hover:bg-gray-800"
                  )}
                >
                  {approvedPlan === plan.id ? 'Approved' : 'Approve Plan'}
                </button>
                
                <button
                  disabled={!!approvedPlan || calling}
                  onClick={() => handleVoiceCall(plan.id)}
                  className="px-4 bg-white border border-gray-300 text-gray-700 rounded-lg font-medium hover:bg-gray-50 flex items-center justify-center transition-all disabled:opacity-50"
                  title="Call manager for approval"
                >
                  {calling ? <Loader2 className="w-5 h-5 animate-spin text-blue-600" /> : <PhoneCall className="w-5 h-5" />}
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
