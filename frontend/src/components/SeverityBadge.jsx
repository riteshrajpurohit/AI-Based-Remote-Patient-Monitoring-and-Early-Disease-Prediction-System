import React from 'react';
import { ShieldCheck, AlertTriangle, AlertOctagon, TrendingUp, TrendingDown, Minus } from 'lucide-react';

export const SeverityBadge = ({ severity, size = 'md' }) => {
  const norm = (severity || 'STABLE').toUpperCase();

  const isGreen = norm.includes('GREEN') || norm.includes('LOW') || norm === 'STABLE';
  const isAmber = norm.includes('AMBER') || norm.includes('MEDIUM') || norm.includes('INCREASING');
  const isRed = norm.includes('RED') || norm.includes('HIGH');

  let bgClass = "bg-emerald-50 text-emerald-700 border-emerald-200";
  let Icon = ShieldCheck;
  let text = severity;

  if (isRed) {
    bgClass = "bg-rose-50 text-rose-700 border-rose-200";
    Icon = AlertOctagon;
  } else if (isAmber) {
    bgClass = "bg-amber-50 text-amber-700 border-amber-200";
    Icon = AlertTriangle;
  }

  const sizeClasses = size === 'sm' 
    ? 'px-2 py-0.5 text-xs' 
    : size === 'lg'
    ? 'px-3 py-1.5 text-sm font-semibold'
    : 'px-2.5 py-1 text-xs font-medium';

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border ${bgClass} ${sizeClasses}`}>
      <Icon className={size === 'sm' ? "w-3 h-3" : "w-4 h-4"} />
      <span>{text}</span>
    </span>
  );
};

export const TrendIndicator = ({ direction, slope }) => {
  const dir = (direction || '').toUpperCase();
  if (dir === 'INCREASING' || (slope && slope > 0.4)) {
    return (
      <span className="inline-flex items-center text-rose-600 font-medium text-xs gap-0.5" title={`Slope: ${slope ?? 'Rising'}`}>
        <TrendingUp className="w-3.5 h-3.5" />
        <span>↑ Rising</span>
      </span>
    );
  }
  if (dir === 'DECREASING' || (slope && slope < -0.4)) {
    return (
      <span className="inline-flex items-center text-emerald-600 font-medium text-xs gap-0.5" title={`Slope: ${slope ?? 'Falling'}`}>
        <TrendingDown className="w-3.5 h-3.5" />
        <span>↓ Falling</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center text-slate-500 font-medium text-xs gap-0.5">
      <Minus className="w-3.5 h-3.5" />
      <span>→ Stable</span>
    </span>
  );
};
