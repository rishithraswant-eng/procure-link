import React, { useState, useEffect } from 'react';
import { UploadCloud, FileText, ArrowRight } from 'lucide-react';
import { apiPost, apiGet } from '../api/client';

export default function UploadScreen({ onComplete }: { onComplete: (contractId: string) => void }) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [buyerName, setBuyerName] = useState('Tata Motors Limited');
  const [volume, setVolume] = useState(500);
  
  const [status, setStatus] = useState<'idle' | 'uploading' | 'processing' | 'done'>('idle');
  const [contractId, setContractId] = useState<string | null>(null);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setSelectedFile(e.target.files[0]);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setSelectedFile(e.dataTransfer.files[0]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;

    setStatus('uploading');
    const formData = new FormData();
    formData.append('file', selectedFile);
    formData.append('buyer_company_name', buyerName);
    formData.append('estimated_monthly_volume', volume.toString());

    try {
      const res = await apiPost<any>('/contracts/upload', formData);
      setContractId(res.contract_id);
      setStatus('processing');
    } catch (err) {
      console.error(err);
      setStatus('idle');
      alert("Upload failed.");
    }
  };

  useEffect(() => {
    if (status !== 'processing' || !contractId) return;

    const interval = setInterval(async () => {
      try {
        const res = await apiGet<any>(`/contracts/${contractId}/analysis`);
        if (res.extraction_status === 'COMPLETE') {
          setStatus('done');
          clearInterval(interval);
          onComplete(contractId);
        }
      } catch (err) {
        console.error(err);
      }
    }, 3000);

    return () => clearInterval(interval);
  }, [status, contractId, onComplete]);

  if (status === 'uploading' || status === 'processing') {
    return (
      <div className="p-6 text-center mt-10 max-w-xl mx-auto">
        <div className="w-10 h-10 border-4 border-[#1A56DB] border-t-transparent rounded-full animate-spin mx-auto mb-6"></div>
        <h2 className="text-xl font-bold text-[#111928]">
          {status === 'uploading' ? 'Uploading Document...' : 'Processing Contract...'}
        </h2>
        <p className="text-sm text-gray-500 mt-2">
          {status === 'uploading' ? 'Sending to secure vault.' : 'Extracting PVC clauses and computing fairness score.'}
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-xl mx-auto py-8 px-4 w-full">
      <h1 className="text-2xl font-bold text-[#111928] mb-2 text-center">Upload Supply Contract</h1>
      <p className="text-sm text-gray-500 mb-8 text-center">Upload PDF contract to analyze PVC fairness.</p>

      <form onSubmit={handleSubmit} className="space-y-6">
        <div
          onDragOver={(e) => e.preventDefault()}
          onDrop={handleDrop}
          className={`bg-white rounded-xl p-10 border-2 border-dashed text-center transition-all cursor-pointer ${
            selectedFile ? 'border-[#1A56DB] bg-blue-50' : 'border-gray-300 hover:border-[#1A56DB]/50'
          }`}
        >
          <input type="file" accept=".pdf" id="pdf-upload" onChange={handleFileChange} className="hidden" />
          <label htmlFor="pdf-upload" className="cursor-pointer block">
            <div className="w-16 h-16 mx-auto rounded-full bg-[#F3F4F6] flex items-center justify-center mb-4">
              {selectedFile ? <FileText className="w-8 h-8 text-[#1A56DB]" /> : <UploadCloud className="w-8 h-8 text-gray-400" />}
            </div>
            {selectedFile ? (
              <div>
                <div className="text-sm font-bold text-[#111928]">{selectedFile.name}</div>
                <div className="text-xs text-[#1A56DB] mt-1 font-medium">Ready for analysis</div>
              </div>
            ) : (
              <div>
                <div className="text-sm font-semibold text-[#111928]">Drag and drop PDF here</div>
                <div className="text-xs text-gray-500 mt-1">or browse files</div>
              </div>
            )}
          </label>
        </div>

        <div className="bg-white rounded-xl p-6 border border-gray-200 space-y-4 shadow-sm">
          <div>
            <label className="text-xs font-bold text-gray-500 uppercase tracking-wide block mb-1">Buyer Company Name</label>
            <input
              type="text"
              value={buyerName}
              onChange={(e) => setBuyerName(e.target.value)}
              className="w-full bg-[#F3F4F6] border-transparent rounded-lg px-4 py-3 text-[#111928] text-sm focus:border-[#1A56DB] focus:ring-1 focus:ring-[#1A56DB]"
              required
            />
          </div>
          <div>
            <label className="text-xs font-bold text-gray-500 uppercase tracking-wide block mb-1">Monthly Supply Volume (MT)</label>
            <input
              type="number"
              value={volume}
              onChange={(e) => setVolume(Number(e.target.value))}
              className="w-full bg-[#F3F4F6] border-transparent rounded-lg px-4 py-3 text-[#111928] text-sm focus:border-[#1A56DB] focus:ring-1 focus:ring-[#1A56DB]"
            />
          </div>
        </div>

        <button
          type="submit"
          className="w-full bg-[#1A56DB] text-white font-bold py-3.5 rounded-lg flex items-center justify-center gap-2 hover:bg-blue-800 transition-colors min-h-[48px]"
        >
          Analyze Contract
          <ArrowRight className="w-5 h-5" />
        </button>
      </form>
    </div>
  );
}
