import React, { useEffect, useState } from 'react';
import { supabase } from "../lib/supabase";
import { Package, Truck, AlertTriangle, Play, CheckCircle } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: (string | undefined | null | false)[]) {
  return twMerge(clsx(inputs));
}

interface Order {
  id: string;
  sku: string;
  quantity_needed: number;
  deadline_dt: string;
  urgency_score: number;
  status: string;
  customers: { name: string; tier: number };
}

export const SupplyIQDashboard: React.FC<{
  onOrderSelect: (orderId: string, status: string) => void;
}> = ({ onOrderSelect }) => {
  const [orders, setOrders] = useState<Order[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchOrders = async () => {
      const { data } = await supabase.from('orders').select('*, customers(name, tier)').order('urgency_score', { ascending: false });
      if (data) setOrders(data);
      setLoading(false);
    };

    fetchOrders();

    const channel = supabase.channel('schema-db-changes')
      .on('postgres_changes', { event: '*', schema: 'public', table: 'orders' }, fetchOrders)
      .subscribe();

    return () => { supabase.removeChannel(channel); };
  }, []);

  const triggerAgent = async (e: React.MouseEvent, orderId: string) => {
    e.stopPropagation();
    try {
      await fetch(`http://localhost:8000/api/v1/supplyiq/orders/${orderId}/trigger`, { method: 'POST' });
    } catch (err) {
      console.error(err);
    }
  };

  if (loading) return <div className="p-8 text-center text-gray-500 animate-pulse">Loading SupplyIQ Data...</div>;

  return (
    <div className="p-4 sm:p-6 max-w-4xl mx-auto space-y-6 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-gray-900 flex items-center gap-2">
            <Truck className="text-blue-600" /> SupplyIQ Autonomous Desk
          </h1>
          <p className="text-sm text-gray-500 mt-1">Triage and autonomous fulfilment</p>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        <div className="px-5 py-4 border-b border-gray-200 bg-gray-50 flex items-center gap-2">
          <Package className="w-5 h-5 text-gray-500" />
          <h2 className="font-semibold text-gray-800">Pending & Active Orders</h2>
        </div>
        <div className="divide-y divide-gray-100">
          {orders.map(o => (
            <div 
              key={o.id} 
              onClick={() => onOrderSelect(o.id, o.status)}
              className="p-5 hover:bg-blue-50/50 cursor-pointer transition-colors group flex items-center justify-between"
            >
              <div>
                <div className="flex items-center gap-3">
                  <span className="font-mono text-sm font-bold text-gray-900">{o.sku}</span>
                  <span className={cn(
                    "text-xs px-2 py-0.5 rounded-full font-medium border",
                    o.status === 'PENDING' ? "bg-amber-50 text-amber-700 border-amber-200" :
                    o.status === 'AGENT_PROCESSING' ? "bg-blue-50 text-blue-700 border-blue-200 animate-pulse" :
                    o.status === 'AWAITING_APPROVAL' ? "bg-purple-50 text-purple-700 border-purple-200" :
                    "bg-green-50 text-green-700 border-green-200"
                  )}>
                    {o.status.replace('_', ' ')}
                  </span>
                  {o.urgency_score > 80 && (
                    <span className="flex items-center gap-1 text-[10px] font-bold text-red-600 bg-red-50 px-2 py-0.5 rounded-full border border-red-200">
                      <AlertTriangle className="w-3 h-3" /> URGENT
                    </span>
                  )}
                </div>
                <div className="text-sm text-gray-500 mt-1 flex items-center gap-4">
                  <span>Customer: {o.customers?.name} (Tier {o.customers?.tier})</span>
                  <span>Qty: {o.quantity_needed}</span>
                  <span>Due: {new Date(o.deadline_dt).toLocaleDateString()}</span>
                </div>
              </div>
              
              <div>
                {o.status === 'PENDING' && (
                  <button 
                    onClick={(e) => triggerAgent(e, o.id)}
                    className="flex items-center gap-1 text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 px-3 py-1.5 rounded-lg shadow-sm transition-all group-hover:scale-105"
                  >
                    <Play className="w-4 h-4 fill-current" /> Auto-Resolve
                  </button>
                )}
                {o.status === 'AWAITING_APPROVAL' && (
                  <button className="flex items-center gap-1 text-sm font-medium text-purple-700 bg-purple-100 px-3 py-1.5 rounded-lg border border-purple-200">
                    Review Plan →
                  </button>
                )}
                {o.status === 'EXECUTING' && (
                  <button className="flex items-center gap-1 text-sm font-medium text-green-700 bg-green-100 px-3 py-1.5 rounded-lg border border-green-200">
                    <CheckCircle className="w-4 h-4" /> Executing
                  </button>
                )}
              </div>
            </div>
          ))}
          {orders.length === 0 && (
            <div className="p-8 text-center text-gray-500">No active orders found.</div>
          )}
        </div>
      </div>
    </div>
  );
};
