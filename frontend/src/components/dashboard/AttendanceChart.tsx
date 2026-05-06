"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { HourlyAttendance } from "@/types";

interface AttendanceChartProps {
  data: HourlyAttendance[];
}

const HOURS = Array.from({ length: 24 }, (_, i) => i);

export function AttendanceChart({ data }: AttendanceChartProps) {
  // Fill missing hours with 0
  const chartData = HOURS.map((hour) => ({
    hour: `${String(hour).padStart(2, "0")}h`,
    count: data.find((d) => d.hour === hour)?.count ?? 0,
  }));

  return (
    <div className="h-64">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 4, right: 4, left: -20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
          <XAxis
            dataKey="hour"
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            tickLine={false}
            axisLine={false}
            interval={2}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            tickLine={false}
            axisLine={false}
            allowDecimals={false}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "#1e293b",
              border: "1px solid #334155",
              borderRadius: "8px",
              color: "#f8fafc",
            }}
            cursor={{ fill: "rgba(59, 130, 246, 0.1)" }}
          />
          <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]} name="Entradas" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
