import React from 'react';
import { useAuth } from '../context/AuthContext';
import { Activity, LogOut, UserCircle2, Stethoscope, Sparkles } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export const Navbar = () => {
  const { user, logout, demoLogin } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleSwitchRole = async (targetRole) => {
    await demoLogin(targetRole);
    navigate(targetRole === 'doctor' ? '/doctor' : '/patient');
  };

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40 shadow-xs">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-sky-600 to-indigo-600 flex items-center justify-center text-white shadow-sm shadow-sky-200">
            <Activity className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-slate-900 tracking-tight text-lg">PT028</span>
              <span className="px-2 py-0.5 text-[10px] font-semibold bg-sky-50 text-sky-700 border border-sky-200 rounded-full">
                AI Platform
              </span>
            </div>
            <p className="text-xs text-slate-500 hidden sm:block">Remote Patient Monitoring & Early Disease Prediction</p>
          </div>
        </div>

        {/* User Info & Actions */}
        {user && (
          <div className="flex items-center gap-4">
            
            {/* Quick Demo Switcher */}
            <div className="hidden md:flex items-center gap-1.5 p-1 bg-slate-100 rounded-lg border border-slate-200 text-xs">
              <span className="text-slate-400 px-1.5">Switch Demo:</span>
              <button
                onClick={() => handleSwitchRole('patient')}
                className={`px-2.5 py-1 rounded-md font-medium transition ${
                  user.role === 'patient' 
                    ? 'bg-white text-slate-900 shadow-xs font-semibold' 
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Rahul (Patient)
              </button>
              <button
                onClick={() => handleSwitchRole('doctor')}
                className={`px-2.5 py-1 rounded-md font-medium transition ${
                  user.role === 'doctor' 
                    ? 'bg-white text-slate-900 shadow-xs font-semibold' 
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                Dr. Rao (Doctor)
              </button>
            </div>

            {/* Profile Pill */}
            <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
              <div className="w-8 h-8 rounded-full bg-slate-100 flex items-center justify-center text-slate-700 font-semibold border border-slate-200 text-xs">
                {user.role === 'doctor' ? <Stethoscope className="w-4 h-4 text-sky-600" /> : <UserCircle2 className="w-5 h-5 text-indigo-600" />}
              </div>
              <div className="hidden sm:block text-left">
                <div className="text-sm font-semibold text-slate-900 leading-tight">{user.name}</div>
                <div className="text-xs text-slate-500 capitalize">{user.role}</div>
              </div>
            </div>

            {/* Logout */}
            <button
              onClick={handleLogout}
              className="p-2 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition"
              title="Logout"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        )}
      </div>
    </header>
  );
};
