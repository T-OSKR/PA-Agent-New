"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import type { StatsData } from "@/lib/types";
import { CATEGORY_CONFIG, PRIORITY_CONFIG, ENGAGEMENT_CONFIG, SOURCE_ICON } from "@/lib/utils";
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, PieChart, Pie } from "recharts";
import { Brain, ArrowLeft, TrendingUp, BookOpen, Archive, Inbox } from "lucide-react";
import Link from "next/link";

const CHART_COLORS = ["#4f6ef7", "#10b981", "#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4"];

export default function StatsPage() {
  const router = useRouter();
  const [stats, setStats] = useState<StatsData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("/api/stats")
      .then((r) => {
        if (r.status === 401) { router.push("/login"); return null; }
        return r.json();
      })
      .then((d) => d && setStats(d))
      .finally(() => setLoading(false));
  }, [router]);

  if (loading) return <div className="min-h-screen flex items-center justify-center text-gray-400">Loading…</div>;
  if (!stats) return null;

  const categoryData = Object.entries(stats.by_category).map(([k, v]) => ({
    name: CATEGORY_CONFIG[k as keyof typeof CATEGORY_CONFIG]?.label ?? k,
    value: v,
    icon: CATEGORY_CONFIG[k as keyof typeof CATEGORY_CONFIG]?.icon ?? "",
  }));

  const priorityData = Object.entries(stats.by_priority).map(([k, v]) => ({
    name: k,
    value: v,
  }));

  const engagementData = Object.entries(stats.by_engagement)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => ({
      name: ENGAGEMENT_CONFIG[k as keyof typeof ENGAGEMENT_CONFIG]?.label ?? k,
      value: v,
    }));

  const sourceData = Object.entries(stats.by_source)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 8)
    .map(([k, v]) => ({ name: k, value: v, icon: SOURCE_ICON[k] ?? "🔗" }));

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 h-14 flex items-center gap-3">
          <Link href="/" className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500">
            <ArrowLeft size={16} />
          </Link>
          <Brain size={18} className="text-brand-600" />
          <span className="font-semibold text-gray-900">Stats</span>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-4 py-6 space-y-6">
        {/* Summary cards */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            { label: "Total saved", value: stats.total, icon: <Inbox size={18} />, color: "text-brand-600" },
            { label: "Hot queue", value: stats.total_hot, icon: <BookOpen size={18} />, color: "text-green-600" },
            { label: "Warm archive", value: stats.total_warm, icon: <Archive size={18} />, color: "text-yellow-600" },
            { label: "Read rate", value: `${stats.read_rate}%`, icon: <TrendingUp size={18} />, color: "text-purple-600" },
          ].map((card) => (
            <div key={card.label} className="bg-white rounded-2xl border border-gray-200 p-5">
              <div className={`${card.color} mb-2`}>{card.icon}</div>
              <div className="text-2xl font-bold text-gray-900">{card.value}</div>
              <div className="text-xs text-gray-500 mt-0.5">{card.label}</div>
            </div>
          ))}
        </div>

        {/* Saves over time */}
        <div className="bg-white rounded-2xl border border-gray-200 p-6">
          <h2 className="font-semibold text-gray-900 mb-4">Saves — last 30 days</h2>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={stats.saved_by_day}>
              <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(v) => v.slice(5)} />
              <YAxis tick={{ fontSize: 10 }} allowDecimals={false} />
              <Tooltip labelFormatter={(v) => String(v)} />
              <Line type="monotone" dataKey="count" stroke="#4f6ef7" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* By category */}
          <div className="bg-white rounded-2xl border border-gray-200 p-6">
            <h2 className="font-semibold text-gray-900 mb-4">By category (hot)</h2>
            <ResponsiveContainer width="100%" height={160}>
              <BarChart data={categoryData} layout="vertical">
                <XAxis type="number" tick={{ fontSize: 10 }} />
                <YAxis type="category" dataKey="name" tick={{ fontSize: 11 }} width={70} />
                <Tooltip />
                <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                  {categoryData.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* By engagement */}
          <div className="bg-white rounded-2xl border border-gray-200 p-6">
            <h2 className="font-semibold text-gray-900 mb-4">Engagement breakdown</h2>
            <ResponsiveContainer width="100%" height={160}>
              <PieChart>
                <Pie data={engagementData} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={65} label={({ name, percent }) => `${name} ${Math.round(percent * 100)}%`} labelLine={false}>
                  {engagementData.map((_, i) => <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>

          {/* By priority */}
          <div className="bg-white rounded-2xl border border-gray-200 p-6">
            <h2 className="font-semibold text-gray-900 mb-4">By priority</h2>
            <div className="space-y-2">
              {priorityData.filter(d => d.value > 0).map((d) => {
                const pc = PRIORITY_CONFIG[d.name as keyof typeof PRIORITY_CONFIG];
                const pct = stats.total_hot > 0 ? Math.round((d.value / stats.total_hot) * 100) : 0;
                return (
                  <div key={d.name} className="flex items-center gap-3">
                    <span className={`text-xs font-medium w-20 shrink-0 ${pc?.color ?? ""}`}>{pc?.label ?? d.name}</span>
                    <div className="flex-1 bg-gray-100 rounded-full h-2">
                      <div className="bg-brand-500 h-2 rounded-full" style={{ width: `${pct}%` }} />
                    </div>
                    <span className="text-xs text-gray-500 w-8 text-right">{d.value}</span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* By source */}
          <div className="bg-white rounded-2xl border border-gray-200 p-6">
            <h2 className="font-semibold text-gray-900 mb-4">By source</h2>
            <div className="space-y-2">
              {sourceData.map((d) => {
                const pct = stats.total > 0 ? Math.round((d.value / stats.total) * 100) : 0;
                return (
                  <div key={d.name} className="flex items-center gap-3">
                    <span className="text-sm w-5 shrink-0">{d.icon}</span>
                    <span className="text-xs text-gray-600 w-20 shrink-0 capitalize">{d.name}</span>
                    <div className="flex-1 bg-gray-100 rounded-full h-2">
                      <div className="bg-green-500 h-2 rounded-full" style={{ width: `${pct}%` }} />
                    </div>
                    <span className="text-xs text-gray-500 w-8 text-right">{d.value}</span>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
