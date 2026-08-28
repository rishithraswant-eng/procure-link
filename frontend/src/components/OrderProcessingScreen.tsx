import React, { useEffect, useState, useRef } from 'react';
import { supabase } from "../lib/supabase";
import { Bot, Check, Loader2, ArrowRight } from 'lucide-react';
import { clsx } from 'clsx';
import { twMerge } from 'tailwind-merge';

function cn(...inputs: (string | undefined | null | false)[]) {
  return twMerge(clsx(inputs));
}

interface ReasoningStep {
  id: string;
  step_number: number;
  tool_name: string;
  reasoning_text: string;
  created_at: string;
}

export const OrderProcessingScreen: React.FC<{
  orderId: string;
  onProceed: () => void;
}> = ({ orderId, onProceed }) => {
  const [steps, setSteps] = useState<ReasoningStep[]>([]);
  const [status, setStatus] = useState('AGENT_PROCESSING');
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Initial fetch
    const fetchData = async () => {
      const { data: orderData } = await supabase.from('orders').select('status').eq('id', orderId).single();
      if (orderData) setStatus(orderData.status);

      const { data: stepData } = await supabase.from('agent_reasoning_log')
        .select('*')
        .eq('order_id', orderId)
        .order('step_number', { ascending: true });
      if (stepData) setSteps(stepData);
    };
    
    fetchData();

    // Subscribe to agent logs
    const logChannel = supabase.channel(`order-logs-${orderId}`)
      .on('postgres_changes', { event: 'INSERT', schema: 'public', table: 'agent_reasoning_log', filter: `order_id=eq.${orderId}` }, (payload) => {
        setSteps(prev => [...prev, payload.new as ReasoningStep]);
      })
      .subscribe();

    // Subscribe to order status
    const statusChannel = supabase.channel(`order-status-${orderId}`)
      .on('postgres_changes', { event: 'UPDATE', schema: 'public', table: 'orders', filter: `id=eq.${orderId}` }, (payload) => {
        setStatus(payload.new.status);
      })
      .subscribe();

    return () => {
      supabase.removeChannel(logChannel);
      supabase.removeChannel(statusChannel);
    };
  }, [orderId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [steps, status]);

  const getToolIcon = (tool: string) => {
    return <Bot className="w-5 h-5 text-blue-500" />;
  };

  return (
    <div className="p-4 sm:p-6 max-w-3xl mx-auto space-y-6">
      <div className="text-center space-y-2 mb-8">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-full bg-blue-100 text-blue-600 mb-2">
          {status === 'AWAITING_APPROVAL' ? <Check className="w-6 h-6" /> : <Loader2 className="w-6 h-6 animate-spin" />}
        </div>
        <h1 className="text-2xl font-bold text-gray-900">
          {status === 'AWAITING_APPROVAL' ? 'Agent Optimization Complete' : 'Agent Optimizing Fulfilment'}
        </h1>
        <p className="text-gray-500">Order #{orderId.split('-')[0]}</p>
      </div>

      <div className="space-y-4 relative before:absolute before:inset-0 before:ml-5 before:-translate-x-px md:before:mx-auto md:before:translate-x-0 before:h-full before:w-0.5 before:bg-gradient-to-b before:from-transparent before:via-slate-300 before:to-transparent">
        {steps.map((step, idx) => (
          <div key={step.id} className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group is-active animate-in fade-in slide-in-from-bottom-4">
            {/* Icon */}
            <div className="flex items-center justify-center w-10 h-10 rounded-full border border-white bg-slate-100 text-slate-500 shadow shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 z-10">
              {getToolIcon(step.tool_name)}
            </div>
            {/* Card */}
            <div className="w-[calc(100%-4rem)] md:w-[calc(50%-2.5rem)] p-4 rounded-xl border border-slate-200 bg-white shadow-sm">
              <div className="flex items-center justify-between space-x-2 mb-1">
                <div className="font-bold text-slate-900 text-sm">{step.tool_name}</div>
                <time className="text-xs font-medium text-indigo-500">Step {step.step_number}</time>
              </div>
              <div className="text-slate-500 text-sm mt-2 font-mono bg-slate-50 p-2 rounded border border-slate-100">
                {step.reasoning_text}
              </div>
            </div>
          </div>
        ))}
        {status === 'AGENT_PROCESSING' && (
          <div className="relative flex items-center justify-between md:justify-normal md:odd:flex-row-reverse group">
            <div className="flex items-center justify-center w-10 h-10 rounded-full border border-white bg-blue-50 text-blue-500 shadow shrink-0 md:order-1 md:group-odd:-translate-x-1/2 md:group-even:translate-x-1/2 z-10">
              <Loader2 className="w-5 h-5 animate-spin" />
            </div>
          </div>
        )}
      </div>
      <div ref={bottomRef} />

      {status === 'AWAITING_APPROVAL' && (
        <div className="fixed bottom-20 sm:bottom-8 left-0 right-0 flex justify-center animate-in slide-in-from-bottom-4">
          <button 
            onClick={onProceed}
            className="flex items-center gap-2 bg-slate-900 text-white px-8 py-3 rounded-full font-bold shadow-xl shadow-slate-900/20 hover:scale-105 transition-all"
          >
            Review Proposed Plans <ArrowRight className="w-5 h-5" />
          </button>
        </div>
      )}
    </div>
  );
};
