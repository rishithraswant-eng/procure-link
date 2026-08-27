import React from 'react';
import { ShieldCheck, FileText, Zap, Award } from 'lucide-react';

interface NavbarProps {
  currentStep: 'onboarding' | 'upload' | 'processing' | 'analysis';
  supplierName?: string;
  onReset: () => void;
}

export const Navbar: React.FC<NavbarProps> = ({ currentStep, supplierName, onReset }) => {
  return (
    <nav className="border-b border-slate-800 bg-slate-900/90 backdrop-blur-md sticky top-0 z-50 px-6 py-4">
      <div className="max-w-7xl mx-auto flex items-center justify-between">
        
        {/* Brand Logo */}
        <div 
          onClick={onReset}
          className="flex items-center gap-3 cursor-pointer group"
        >
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-cyan-500 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20 group-hover:scale-105 transition-transform">
            <ShieldCheck className="w-6 h-6 text-slate-950 font-bold" />
          </div>
          <div>
            <div className="font-extrabold text-xl tracking-tight bg-gradient-to-r from-white via-slate-100 to-cyan-400 bg-clip-text text-transparent">
              ProcureLink
            </div>
            <div className="text-xs font-semibold text-cyan-400/80 tracking-wider uppercase">
              Contract Intelligence Platform
            </div>
          </div>
        </div>

        {/* Step Indicators */}
        <div className="hidden md:flex items-center gap-6 text-xs font-medium bg-slate-950/60 px-5 py-2 rounded-full border border-slate-800">
          <div className={`flex items-center gap-2 ${currentStep === 'onboarding' ? 'text-cyan-400 font-bold' : 'text-slate-500'}`}>
            <span className="w-5 h-5 rounded-full bg-slate-800 flex items-center justify-center text-[10px]">1</span>
            Onboarding
          </div>
          <span className="text-slate-700">→</span>
          <div className={`flex items-center gap-2 ${currentStep === 'upload' ? 'text-cyan-400 font-bold' : 'text-slate-500'}`}>
            <FileText className="w-4 h-4" />
            Upload PDF
          </div>
          <span className="text-slate-700">→</span>
          <div className={`flex items-center gap-2 ${currentStep === 'processing' ? 'text-cyan-400 font-bold' : 'text-slate-500'}`}>
            <Zap className="w-4 h-4 animate-pulse" />
            AI Processing
          </div>
          <span className="text-slate-700">→</span>
          <div className={`flex items-center gap-2 ${currentStep === 'analysis' ? 'text-cyan-400 font-bold' : 'text-slate-500'}`}>
            <Award className="w-4 h-4" />
            Fairness Analysis
          </div>
        </div>

        {/* Supplier Profile Badge */}
        <div className="flex items-center gap-3">
          <div className="text-right hidden sm:block">
            <div className="text-xs font-semibold text-slate-200">{supplierName || 'Rajesh Industries'}</div>
            <div className="text-[10px] text-cyan-400">GSTIN: 27AABCU9603R1ZM</div>
          </div>
          <div className="w-8 h-8 rounded-full bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 font-bold text-xs flex items-center justify-center">
            MSME
          </div>
        </div>

      </div>
    </nav>
  );
};
