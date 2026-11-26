import React from 'react';
import { ShieldAlert } from 'lucide-react';

export const Footer = () => {
  return (
    <footer className="mt-auto border-t border-slate-200 bg-white py-4 px-4 text-center">
      <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-center gap-2 text-xs text-slate-500">
        <div className="flex items-center gap-1.5 text-amber-600 font-medium">
          <ShieldAlert className="w-3.5 h-3.5" />
          <span>Clinical Safety Notice:</span>
        </div>
        <p className="tracking-tight text-slate-600">
          AI-Assisted Risk Assessment & Early-Warning Decision Support — Not for Autonomous Clinical Diagnosis.
        </p>
      </div>
    </footer>
  );
};
