'use client';

import { useEffect, useState } from 'react';
import { 
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area 
} from 'recharts';
import { 
  Thermometer, Droplets, Waves, Settings, Activity, AlertTriangle, ArrowUp, ArrowDown, ShieldCheck
} from 'lucide-react';

import { MetricCard } from '@/components/MetricCard';
import { SettingsModal } from '@/components/SettingsModal';
import { ThemeToggle } from '@/components/ThemeToggle';
import { SystemChat } from '@/components/SystemChat';
import { LogModal } from '@/components/LogModal';
import { deriveDashboardStatus, type SystemSettings } from '@/domain/aquatrack';
import { useDashboardData } from '@/hooks/useDashboardData';

export default function Home() {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [isLogOpen, setIsLogOpen] = useState(false);
  const {
    snapshot,
    settings,
    liveConnectionState,
    saving,
    updateSettings,
    setSettingsModalOpen,
  } = useDashboardData();

  useEffect(() => {
    setSettingsModalOpen(isModalOpen);
  }, [isModalOpen, setSettingsModalOpen]);

  const handleUpdateSettings = async (newSettings: SystemSettings) => {
    await updateSettings(newSettings);
    setIsModalOpen(false);
  };

  const status = deriveDashboardStatus(snapshot, settings);

  if (!snapshot.live || !status) return <div className="min-h-screen bg-slate-50 flex items-center justify-center">Loading...</div>;

  const {
    currentTemp,
    currentWater,
    dhtOffline,
    waterOffline,
    isTempAlert,
    isWaterAlert,
    isCritical,
  } = status;
  const displaySettings = settings ?? snapshot.settings;
  const liveConnected = liveConnectionState === 'connected';

  return (
    <main className="min-h-screen bg-[var(--background)] text-[var(--foreground)] font-sans p-4 md:p-8 transition-colors duration-300">
      <div className="max-w-6xl mx-auto">
        
        {/* Header Section */}
        <header className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6 mb-8 pb-6 border-b border-slate-200 dark:border-slate-800">
          <div className="space-y-1">
            <h1 className="text-2xl md:text-3xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
              AquaTrack <span className="text-blue-600 dark:text-blue-400 font-light">Dashboard</span>
            </h1>
            <div className="flex flex-col sm:flex-row sm:items-center gap-2 sm:gap-4 text-[10px] font-bold uppercase tracking-widest text-slate-500 dark:text-slate-400">
              <div className="flex items-center gap-2">
                <span className={`w-2 h-2 rounded-full ${isCritical ? 'bg-amber-500 animate-pulse' : 'bg-emerald-500'}`} />
                {isCritical ? 'Alerts Active' : 'System Operational'}
              </div>
              <span className="hidden sm:inline text-slate-300 dark:text-slate-700">|</span>
              <div className={`flex items-center gap-2 ${liveConnected ? 'text-emerald-600 dark:text-emerald-400' : 'text-amber-600 dark:text-amber-400'}`}>
                <span className={`w-2 h-2 rounded-full ${liveConnected ? 'bg-emerald-500' : 'bg-amber-500 animate-pulse'}`} />
                MQTT {liveConnectionState}
              </div>
              <span className="hidden sm:inline text-slate-300 dark:text-slate-700">|</span>
              <div className="flex items-center gap-2 text-blue-600 dark:text-blue-400">
                Mudabbir #105281389
              </div>
            </div>
          </div>
          
          <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
            <div className="flex-1 md:flex-none">
              <ThemeToggle />
            </div>
            <button 
              onClick={() => setIsModalOpen(true)}
              className="flex items-center justify-center gap-2 px-4 py-2 bg-[var(--card)] text-[var(--foreground)] border border-[var(--border)] rounded-lg text-xs font-bold hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors shadow-sm active:scale-95"
            >
              <Settings size={14} /> Configure
            </button>
            <div className={`px-4 py-2 rounded-lg text-[10px] font-black tracking-widest border flex-1 md:flex-none text-center ${isCritical ? 'bg-amber-50 border-amber-200 text-amber-700' : 'bg-emerald-50 border-emerald-200 text-emerald-700'}`}>
              {isCritical ? 'CRITICAL' : 'OPTIMAL'}
            </div>
          </div>
        </header>

        {/* Unified Real-time Telemetry & Analytics Grid - 3x3 */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 md:gap-6 mb-8">
          <MetricCard 
            label="Current Temperature"
            value={currentTemp}
            unit="°C"
            icon={Thermometer}
            colorClass="text-rose-600"
            subValue={`Target Range: ${displaySettings?.temp_min ?? 20}° - ${displaySettings?.temp_max ?? 35}°C`}
            alert={isTempAlert}
            isOffline={dhtOffline}
          />
          <MetricCard 
            label="Relative Humidity"
            value={snapshot.live.humidity}
            unit="%"
            icon={Droplets}
            colorClass="text-blue-600"
            subValue={dhtOffline ? 'Sensor Offline' : 'DHT11 Digital Input'}
            isOffline={dhtOffline}
          />
          <MetricCard 
            label="Tank Water Level"
            value={currentWater}
            icon={Waves}
            colorClass="text-cyan-600"
            subValue={waterOffline ? 'Sensor Offline' : currentWater < (displaySettings?.water_threshold ?? 100) ? 'Below Threshold' : 'Level Stable'}
            alert={isWaterAlert}
            isOffline={waterOffline}
          />
          
          <MetricCard 
            label="Avg. Temperature"
            value={snapshot.analytics?.avg_temp ?? undefined}
            unit="°C"
            icon={Activity}
            colorClass="text-slate-600"
            subValue="Computed Session Mean"
          />
          <MetricCard 
            label="All-Time Max"
            value={snapshot.analytics?.max_temp ?? undefined}
            unit="°C"
            icon={ArrowUp}
            colorClass="text-rose-600"
            subValue="Highest Recorded Peak"
          />
          <MetricCard 
            label="All-Time Min"
            value={snapshot.analytics?.min_temp ?? undefined}
            unit="°C"
            icon={ArrowDown}
            colorClass="text-blue-600"
            subValue="Lowest Recorded Dip"
          />

          <MetricCard 
            label="Thermal Monitoring"
            value={dhtOffline ? 'FAULT' : (isTempAlert ? 'BREACH' : 'NOMINAL')}
            icon={ShieldCheck}
            colorClass={dhtOffline || isTempAlert ? 'text-rose-600' : 'text-emerald-600'}
            subValue={dhtOffline ? 'Sensor Interface Offline' : (isTempAlert ? 'Immediate Action Required' : 'Within Safe Parameters')}
            alert={dhtOffline || isTempAlert}
          />
          <MetricCard 
            label="Fluid Volume Control"
            value={waterOffline ? 'FAULT' : (isWaterAlert ? 'LOW' : 'OPTIMAL')}
            icon={Waves}
            colorClass={waterOffline || isWaterAlert ? 'text-rose-600' : 'text-emerald-600'}
            subValue={waterOffline ? 'Sensor Interface Offline' : (isWaterAlert ? 'Volume Below Threshold' : 'Supply Levels Stable')}
            alert={waterOffline || isWaterAlert}
          />
          <MetricCard 
            label="Hardware Interface"
            value={dhtOffline || waterOffline ? 'FAULT' : 'STABLE'}
            icon={Activity}
            colorClass={dhtOffline || waterOffline ? 'text-rose-600' : 'text-emerald-600'}
            subValue={dhtOffline || waterOffline ? 'Interface Error Detected' : 'Bus Connectivity Active'}
            alert={dhtOffline || waterOffline}
          />
        </div>

        {/* Chart */}
        <div className="bg-[var(--card)] border border-[var(--border)] rounded-xl p-6 shadow-sm mb-8 transition-colors duration-300">
          <div className="flex justify-between items-center mb-6">
            <div>
              <h2 className="text-sm font-bold text-[var(--foreground)] uppercase tracking-widest flex items-center gap-2">
                <Activity size={16} className="text-blue-600 dark:text-blue-400" /> Historical Telemetry
              </h2>
              <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-1 uppercase">Sampled every 2 seconds | Window: 24 Points</p>
            </div>
          </div>
          <div className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={snapshot.history}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                <XAxis dataKey="timestamp" hide />
                <YAxis domain={[displaySettings?.chart_min ?? 20, displaySettings?.chart_max ?? 35]} stroke="#94a3b8" fontSize={10} />
                <Tooltip 
                  contentStyle={{ backgroundColor: 'var(--card)', borderColor: 'var(--border)', borderRadius: '8px', fontSize: '10px' }}
                  itemStyle={{ fontWeight: 'bold' }}
                />
                <Area type="monotone" dataKey="temperature" stroke="#2563eb" fill="url(#colorTemp)" fillOpacity={1} strokeWidth={3} />
                <defs>
                  <linearGradient id="colorTemp" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#2563eb" stopOpacity={0.15}/>
                    <stop offset="95%" stopColor="#2563eb" stopOpacity={0}/>
                  </linearGradient>
                </defs>
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Incident Intelligence Panel */}
        <div 
          onClick={() => setIsLogOpen(true)}
          className="bg-[var(--card)] border border-[var(--border)] rounded-xl p-6 shadow-sm cursor-pointer hover:border-blue-500/30 transition-all group mb-8"
        >
          <div className="flex justify-between items-center mb-6">
            <div>
              <h3 className="text-sm font-bold uppercase tracking-widest text-[var(--foreground)] flex items-center gap-2">
                <AlertTriangle size={16} className="text-amber-500" /> Intelligence Incident Log
              </h3>
              <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-1 uppercase">Full persistence audit trail | Captured Events</p>
            </div>
            <span className="px-3 py-1 bg-blue-50 dark:bg-blue-950/30 text-blue-600 dark:text-blue-400 text-[10px] font-black rounded-full group-hover:bg-blue-600 group-hover:text-white transition-colors">VIEW ALL RECORDS</span>
          </div>
          
          <div className="space-y-3">
            {snapshot.incidents.length === 0 ? (
              <div className="p-8 rounded-2xl bg-slate-50/50 dark:bg-slate-800/20 border border-dashed border-slate-200 dark:border-slate-700 flex flex-col items-center justify-center gap-2 text-center">
                <ShieldCheck className="text-slate-300 dark:text-slate-600" size={32} />
                <p className="text-xs font-bold text-slate-400 uppercase tracking-widest">No critical incidents recorded in database.</p>
              </div>
            ) : (
              snapshot.incidents.slice(0, 3).map((incident) => (
                <div key={incident.id} className={`p-4 rounded-xl border flex items-center gap-4 transition-all hover:translate-x-1 ${
                  incident.severity === 'high' ? 'bg-rose-50/30 border-rose-100 text-rose-900 dark:bg-rose-950/10 dark:border-rose-900/50 dark:text-rose-200' : 
                  incident.severity === 'medium' ? 'bg-amber-50/30 border-amber-100 text-amber-900 dark:bg-amber-950/10 dark:border-amber-900/50 dark:text-amber-200' : 
                  'bg-blue-50/30 border-blue-100 text-blue-900 dark:bg-blue-950/10 dark:border-blue-900/50 dark:text-blue-200'
                }`}>
                  <div className="text-[10px] font-mono opacity-60 bg-white/50 dark:bg-black/20 px-2 py-1 rounded-md">{incident.timestamp}</div>
                  <div className="flex-1 text-xs font-bold uppercase tracking-tight truncate">{incident.message}</div>
                  <div className={`w-2 h-2 rounded-full ${
                    incident.severity === 'high' ? 'bg-rose-500 shadow-[0_0_8px_rgba(244,63,94,0.6)]' : 
                    incident.severity === 'medium' ? 'bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.6)]' : 
                    'bg-blue-500 shadow-[0_0_8px_rgba(59,130,246,0.6)]'
                  }`} />
                </div>
              ))
            )}
          </div>
        </div>

        {/* Global Critical Warning */}
        {isCritical && (
          <div className="mb-8 p-4 bg-rose-50 dark:bg-rose-950/20 border border-rose-200 dark:border-rose-900/50 rounded-lg flex items-center gap-3 text-rose-800 dark:text-rose-200 transition-colors animate-pulse">
            <AlertTriangle size={18} />
            <span className="text-xs font-black uppercase tracking-widest">
              Emergency Protocol Active: Immediate physical layer inspection required.
            </span>
          </div>
        )}
      </div>

      {/* Modals */}
      <SettingsModal 
        isOpen={isModalOpen} 
        onClose={() => setIsModalOpen(false)} 
        settings={settings}
        onSave={handleUpdateSettings}
        isSaving={saving}
      />
      <LogModal 
        isOpen={isLogOpen}
        onClose={() => setIsLogOpen(false)}
        incidents={snapshot.incidents}
      />
      <SystemChat 
        currentTemp={currentTemp} 
        currentWater={currentWater} 
        isCritical={isCritical} 
      />
    </main>
  );
}
