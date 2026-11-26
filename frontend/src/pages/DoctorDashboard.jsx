import React, { useState, useEffect } from 'react';
import { 
  patientsAPI, 
  predictionsAPI, 
  alertsAPI 
} from '../api';
import { SeverityBadge, TrendIndicator } from '../components/SeverityBadge';
import { 
  Users, 
  AlertOctagon, 
  AlertTriangle, 
  ShieldCheck, 
  ChevronRight, 
  Search, 
  Check, 
  Heart, 
  Droplets, 
  Activity, 
  X, 
  BarChart2, 
  Calendar,
  Sparkles,
  TrendingUp,
  Stethoscope
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
  LineChart,
  Line,
  ReferenceLine
} from 'recharts';

export const DoctorDashboard = () => {
  const [patients, setPatients] = useState([]);
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedPatientId, setSelectedPatientId] = useState(null);

  // Deep-dive state
  const [deepDivePatient, setDeepDivePatient] = useState(null);
  const [deepDiveTrends, setDeepDiveTrends] = useState(null);
  const [deepDivePredictions, setDeepDivePredictions] = useState([]);
  const [deepDiveExplanation, setDeepDiveExplanation] = useState(null);
  const [selectedDiseaseForXAI, setSelectedDiseaseForXAI] = useState('cardiovascular');
  const [loadingDeepDive, setLoadingDeepDive] = useState(false);

  const fetchData = async () => {
    try {
      const [patList, alertList] = await Promise.all([
        patientsAPI.getAll(),
        alertsAPI.getAll()
      ]);
      setPatients(patList);
      setAlerts(alertList);

      // Auto-select first patient if none selected
      if (!selectedPatientId && patList.length > 0) {
        setSelectedPatientId(patList[0].id);
      }
    } catch (err) {
      console.error("Error loading doctor dashboard:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const loadPatientDeepDive = async (pid) => {
    setSelectedPatientId(pid);
    setLoadingDeepDive(true);
    try {
      const [pData, tData, pList] = await Promise.all([
        patientsAPI.getById(pid),
        predictionsAPI.getTrends(pid),
        predictionsAPI.getPatientPredictions(pid)
      ]);
      setDeepDivePatient(pData);
      setDeepDiveTrends(tData);
      setDeepDivePredictions(pList);

      // Load explanation for the selected disease
      const targetPred = pList.find(p => p.disease.toLowerCase() === selectedDiseaseForXAI.toLowerCase()) || pList[0];
      if (targetPred) {
        const exp = await predictionsAPI.getExplanations(targetPred.id);
        setDeepDiveExplanation(exp);
      } else {
        setDeepDiveExplanation(null);
      }
    } catch (err) {
      console.error("Error loading patient deep-dive:", err);
    } finally {
      setLoadingDeepDive(false);
    }
  };

  useEffect(() => {
    if (selectedPatientId) {
      loadPatientDeepDive(selectedPatientId);
    }
  }, [selectedPatientId]);

  const handleDiseaseTabChange = async (diseaseKey) => {
    setSelectedDiseaseForXAI(diseaseKey);
    const targetPred = deepDivePredictions.find(p => p.disease.toLowerCase() === diseaseKey.toLowerCase());
    if (targetPred) {
      try {
        const exp = await predictionsAPI.getExplanations(targetPred.id);
        setDeepDiveExplanation(exp);
      } catch (e) {
        console.error(e);
      }
    } else {
      setDeepDiveExplanation(null);
    }
  };

  const handleAcknowledgeAlert = async (alertId) => {
    try {
      await alertsAPI.acknowledge(alertId);
      // Refresh local alerts list
      setAlerts(prev => prev.map(a => a.id === alertId ? { ...a, status: 'ACKNOWLEDGED' } : a));
    } catch (err) {
      console.error("Failed to acknowledge alert:", err);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[80vh] flex flex-col items-center justify-center gap-3">
        <Activity className="w-8 h-8 text-sky-600 animate-spin" />
        <p className="text-sm font-medium text-slate-500">Loading Clinical Triage & Patient Telemetry...</p>
      </div>
    );
  }

  // Calculate Triage KPI metrics
  const totalCount = patients.length;
  const activeAlerts = alerts.filter(a => a.status === 'ACTIVE');
  const highRiskCount = alerts.filter(a => a.severity === 'RED' && a.status === 'ACTIVE').length;
  const amberCount = alerts.filter(a => a.severity === 'AMBER' && a.status === 'ACTIVE').length;
  const stableCount = Math.max(0, totalCount - highRiskCount - amberCount);

  // Enrich patient list with top alerts and urgency ranking
  const enrichedPatients = patients.map(p => {
    const pAlerts = activeAlerts.filter(a => a.patient_id === p.id);
    const hasRed = pAlerts.some(a => a.severity === 'RED');
    const hasAmber = pAlerts.some(a => a.severity === 'AMBER');
    const urgencyScore = hasRed ? 3 : hasAmber ? 2 : 1;
    const topAlert = pAlerts[0] || null;

    return {
      ...p,
      urgencyScore,
      topAlert,
      activeAlertsCount: pAlerts.length
    };
  });

  // Sort by highest urgency first
  enrichedPatients.sort((a, b) => b.urgencyScore - a.urgencyScore);

  // Filter by search
  const filteredPatients = enrichedPatients.filter(p =>
    p.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    p.email.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Format Recharts data for deep-dive vitals
  const vitalsChartData = (deepDiveTrends?.vitals_history || []).map((m, idx) => ({
    day: `D${idx + 1}`,
    systolic_bp: m.systolic_bp,
    glucose: m.glucose,
    heart_rate: m.heart_rate,
    spo2: m.spo2
  }));

  // Format technical SHAP data for horizontal bar chart
  const shapChartData = (deepDiveExplanation?.doctor_technical || []).map(f => ({
    name: f.display_name,
    shap_value: f.shap_value,
    impact: f.impact,
    direction: f.direction,
    importance_pct: f.relative_importance_pct
  }));

  const activePatientAlerts = alerts.filter(a => a.patient_id === selectedPatientId && a.status === 'ACTIVE');

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
      
      {/* 1. TRIAGE KPI STRIP */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Stethoscope className="w-6 h-6 text-sky-600" />
              <span>Clinician Oversight & Triage Dashboard</span>
            </h1>
            <p className="text-xs text-slate-500">Real-time cohort monitoring, early disease risk prediction & SHAP attribution</p>
          </div>
          <span className="text-xs font-semibold px-3 py-1 bg-sky-50 text-sky-700 border border-sky-200 rounded-full">
            Active Cohort: {totalCount} Patients
          </span>
        </div>

        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          
          <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-xs flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-slate-100 flex items-center justify-center text-slate-700">
              <Users className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xs font-medium text-slate-500">Total Monitored</div>
              <div className="text-2xl font-bold text-slate-900">{totalCount}</div>
            </div>
          </div>

          <div className="bg-white rounded-2xl p-4 border border-rose-200 bg-rose-50/20 shadow-xs flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-rose-100 flex items-center justify-center text-rose-600">
              <AlertOctagon className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xs font-semibold text-rose-600">High Risk (Immediate)</div>
              <div className="text-2xl font-extrabold text-rose-700">{highRiskCount}</div>
            </div>
          </div>

          <div className="bg-white rounded-2xl p-4 border border-amber-200 bg-amber-50/20 shadow-xs flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-amber-100 flex items-center justify-center text-amber-600">
              <AlertTriangle className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xs font-semibold text-amber-600">Increasing Velocity (Amber)</div>
              <div className="text-2xl font-extrabold text-amber-700">{amberCount}</div>
            </div>
          </div>

          <div className="bg-white rounded-2xl p-4 border border-emerald-200 bg-emerald-50/20 shadow-xs flex items-center gap-3">
            <div className="w-12 h-12 rounded-xl bg-emerald-100 flex items-center justify-center text-emerald-600">
              <ShieldCheck className="w-6 h-6" />
            </div>
            <div>
              <div className="text-xs font-semibold text-emerald-600">Stable Baseline (Green)</div>
              <div className="text-2xl font-extrabold text-emerald-700">{stableCount}</div>
            </div>
          </div>

        </div>
      </div>

      {/* 2. PRIORITY PATIENT TRIAGE TABLE */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
        
        {/* Table Header & Search */}
        <div className="p-4 sm:p-6 border-b border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">Priority Patient Triage</h2>
            <p className="text-xs text-slate-500">Ranked by risk trajectory urgency and consecutive baseline deviations</p>
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search patient name..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 text-xs border border-slate-300 rounded-xl focus:ring-2 focus:ring-sky-500 focus:outline-hidden"
            />
          </div>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-600">
            <thead className="bg-slate-50 text-[11px] font-bold text-slate-700 uppercase tracking-wider border-b border-slate-200">
              <tr>
                <th className="py-3 px-4">Patient</th>
                <th className="py-3 px-4">Age / Gender</th>
                <th className="py-3 px-4">Current Vitals</th>
                <th className="py-3 px-4">Alert Severity</th>
                <th className="py-3 px-4">Active Warning</th>
                <th className="py-3 px-4 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filteredPatients.map(p => {
                const isSelected = p.id === selectedPatientId;
                const latest = p.latest_vitals || {};
                const alertSev = p.topAlert ? p.topAlert.severity : 'GREEN';

                return (
                  <tr
                    key={p.id}
                    className={`transition hover:bg-slate-50/80 cursor-pointer ${
                      isSelected ? 'bg-sky-50/40 font-medium' : ''
                    }`}
                    onClick={() => setSelectedPatientId(p.id)}
                  >
                    <td className="py-3.5 px-4 font-semibold text-slate-900 flex items-center gap-2">
                      <div className="w-7 h-7 rounded-full bg-slate-100 border border-slate-200 flex items-center justify-center font-bold text-[11px] text-slate-700">
                        {p.name.charAt(0)}
                      </div>
                      <div>
                        <div>{p.name}</div>
                        <div className="text-[10px] text-slate-400 font-normal">{p.email}</div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4">{p.age} yrs / {p.gender}</td>
                    <td className="py-3.5 px-4">
                      <span className="font-semibold text-slate-800">
                        {latest.systolic_bp || '-'}/{latest.diastolic_bp || '-'}
                      </span>
                      <span className="text-[10px] text-slate-400 ml-1">mmHg | {latest.heart_rate || '-'} bpm</span>
                    </td>
                    <td className="py-3.5 px-4">
                      <SeverityBadge severity={alertSev} size="sm" />
                    </td>
                    <td className="py-3.5 px-4 max-w-xs truncate text-[11px] text-slate-600">
                      {p.topAlert ? p.topAlert.message : "Stable within baseline bounds."}
                    </td>
                    <td className="py-3.5 px-4 text-right">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedPatientId(p.id);
                        }}
                        className={`px-3 py-1 text-xs font-semibold rounded-lg border transition ${
                          isSelected
                            ? 'bg-sky-600 text-white border-sky-600'
                            : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                        }`}
                      >
                        {isSelected ? 'Inspecting' : 'Inspect'}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* 3. CLINICAL DEEP-DIVE INSPECTION PANEL */}
      {deepDivePatient && (
        <div className="bg-white rounded-2xl border-2 border-sky-100 shadow-md p-6 space-y-6">
          
          {/* Deep-Dive Header */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-4 border-b border-slate-100">
            <div>
              <div className="flex items-center gap-3">
                <span className="text-xs px-2.5 py-1 bg-sky-100 text-sky-800 font-bold rounded-md uppercase tracking-wider">
                  Patient Deep-Dive
                </span>
                <h3 className="text-xl font-bold text-slate-900">{deepDivePatient.name}</h3>
                <SeverityBadge severity={deepDiveTrends?.overall_monitoring_status || "STABLE"} size="sm" />
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Age: {deepDivePatient.age} | BMI: {deepDivePatient.bmi} | Height: {deepDivePatient.height} cm | Weight: {deepDivePatient.weight} kg
                {deepDivePatient.medical_history && ` | History: ${deepDivePatient.medical_history}`}
              </p>
            </div>

            {/* Risk Trajectory Banner for this patient */}
            <div className="flex items-center gap-2 p-2 bg-slate-100 rounded-xl text-xs font-medium border border-slate-200">
              <span className="text-slate-500">Trajectory:</span>
              <span className="font-bold text-slate-900">{deepDiveTrends?.risk_trajectory}</span>
            </div>
          </div>

          {/* Deep-Dive Active Alerts & Acknowledgment */}
          {activePatientAlerts.length > 0 && (
            <div className="bg-rose-50/50 border border-rose-200 rounded-xl p-4">
              <h4 className="text-xs font-bold text-rose-900 uppercase tracking-wider mb-2 flex items-center gap-1.5">
                <AlertOctagon className="w-4 h-4 text-rose-600" />
                <span>Active Unacknowledged Alerts ({activePatientAlerts.length})</span>
              </h4>
              <div className="space-y-2">
                {activePatientAlerts.map(a => (
                  <div key={a.id} className="flex items-center justify-between p-2.5 bg-white rounded-lg border border-rose-100 text-xs gap-3">
                    <div className="flex items-center gap-2">
                      <SeverityBadge severity={a.severity} size="sm" />
                      <span className="font-medium text-slate-800">{a.message}</span>
                    </div>
                    <button
                      onClick={() => handleAcknowledgeAlert(a.id)}
                      className="px-2.5 py-1 bg-slate-900 hover:bg-slate-800 text-white rounded-md text-[11px] font-semibold flex items-center gap-1 transition shrink-0"
                    >
                      <Check className="w-3 h-3" />
                      <span>Acknowledge</span>
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Longitudinal Vitals & Baseline Chart */}
          <div className="space-y-2">
            <h4 className="text-xs font-bold text-slate-800 uppercase tracking-wider">
              Longitudinal Telemetry Progression (Past 7+ Days)
            </h4>
            <div className="h-64 w-full bg-slate-50/50 rounded-xl p-2 border border-slate-100">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={vitalsChartData} margin={{ top: 10, right: 20, left: -10, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="day" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#ffffff',
                      borderColor: '#cbd5e1',
                      borderRadius: '0.5rem',
                      fontSize: '11px'
                    }}
                  />
                  <Line type="monotone" dataKey="systolic_bp" name="Systolic BP (mmHg)" stroke="#e11d48" strokeWidth={2} dot={{ r: 3 }} />
                  <Line type="monotone" dataKey="glucose" name="Glucose (mg/dL)" stroke="#f59e0b" strokeWidth={2} dot={{ r: 3 }} />
                  <Line type="monotone" dataKey="heart_rate" name="Heart Rate (bpm)" stroke="#6366f1" strokeWidth={1.5} dot={{ r: 2.5 }} />
                  <Line type="monotone" dataKey="spo2" name="SpO2 (%)" stroke="#0284c7" strokeWidth={1.5} dot={{ r: 2.5 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 4. TECHNICAL SHAP EXPLAINABILITY PANEL */}
          <div className="space-y-4 pt-4 border-t border-slate-100">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div>
                <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <BarChart2 className="w-4 h-4 text-indigo-600" />
                  <span>Technical SHAP Feature Attribution (Clinician Chart)</span>
                </h4>
                <p className="text-xs text-slate-500">Quantified TreeExplainer / LinearExplainer impact values on positive disease risk</p>
              </div>

              {/* Disease selector tabs for XAI */}
              <div className="flex rounded-lg bg-slate-100 p-1 text-xs font-semibold">
                {['cardiovascular', 'diabetes', 'kidney', 'liver'].map(dKey => (
                  <button
                    key={dKey}
                    onClick={() => handleDiseaseTabChange(dKey)}
                    className={`px-2.5 py-1 rounded-md capitalize transition ${
                      selectedDiseaseForXAI === dKey
                        ? 'bg-white text-slate-900 shadow-2xs font-bold'
                        : 'text-slate-500 hover:text-slate-900'
                    }`}
                  >
                    {dKey}
                  </button>
                ))}
              </div>
            </div>

            {/* Horizontal SHAP Impact Bar Chart */}
            <div className="bg-slate-50/70 p-4 rounded-xl border border-slate-200">
              <div className="text-xs font-semibold text-slate-700 mb-2 flex items-center justify-between">
                <span>Top Biometric Feature Contributions (Log-Odds Impact):</span>
                <span className="text-[11px] font-normal text-slate-400">
                  <span className="text-rose-600 font-semibold">■ Red:</span> Increases Risk | <span className="text-emerald-600 font-semibold">■ Green:</span> Protective / Decreases Risk
                </span>
              </div>

              {shapChartData.length > 0 ? (
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      layout="vertical"
                      data={shapChartData}
                      margin={{ top: 5, right: 30, left: 60, bottom: 5 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
                      <XAxis type="number" stroke="#94a3b8" fontSize={10} tickLine={false} />
                      <YAxis
                        type="category"
                        dataKey="name"
                        stroke="#475569"
                        fontSize={11}
                        tickLine={false}
                        width={90}
                      />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#ffffff',
                          borderColor: '#cbd5e1',
                          borderRadius: '0.5rem',
                          fontSize: '11px'
                        }}
                        formatter={(val, name, item) => [
                          `${val.toFixed(4)} (${item.payload.direction})`,
                          "SHAP Value"
                        ]}
                      />
                      <Bar dataKey="shap_value" radius={[0, 4, 4, 0]}>
                        {shapChartData.map((entry, index) => (
                          <Cell
                            key={`cell-${index}`}
                            fill={entry.direction === 'increases risk' ? '#f43f5e' : '#10b981'}
                          />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-40 flex items-center justify-center text-xs text-slate-400">
                  No SHAP explanations available for this model yet.
                </div>
              )}
            </div>
          </div>

        </div>
      )}

    </div>
  );
};
