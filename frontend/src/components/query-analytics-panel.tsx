"use client"

import { useEffect, useMemo, useState } from "react"
import {
  BarChart3,
  Download,
  FileDown,
  FileSpreadsheet,
  FileText,
  LineChart as LineChartIcon,
  PieChart as PieChartIcon,
} from "lucide-react"
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { cn } from "@/lib/utils"

type ChartType = "bar" | "line" | "pie"
type ColumnKind = "numeric" | "temporal" | "category"

interface QueryAnalyticsPanelProps {
  rows: Array<Record<string, unknown>>
  query?: string
  title?: string
}

interface AnalyticsColumnMeta {
  key: string
  kind: ColumnKind
}

interface AnalyticsConfig {
  labelKey: string
  valueKeys: string[]
  recommendedChart: ChartType
}

const CHART_COLORS = [
  "#2563EB",
  "#F97316",
  "#059669",
  "#7C3AED",
  "#DC2626",
  "#0891B2",
]

function formatDisplayValue(value: unknown): string {
  if (value === null || value === undefined) return "-"
  if (typeof value === "number") return Number.isInteger(value) ? value.toString() : value.toFixed(2)
  if (typeof value === "boolean") return value ? "True" : "False"
  if (typeof value === "object") return JSON.stringify(value)
  return String(value)
}

function isFiniteNumberValue(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value)
}

function parseNumericValue(value: unknown): number | null {
  if (isFiniteNumberValue(value)) return value
  if (typeof value === "string") {
    const trimmed = value.trim().replaceAll(",", "")
    if (!trimmed) return null
    const parsed = Number(trimmed)
    return Number.isFinite(parsed) ? parsed : null
  }
  return null
}

function isLikelyTemporalValue(value: unknown): boolean {
  if (typeof value !== "string" && !(value instanceof Date)) return false
  const candidate = value instanceof Date ? value.toISOString() : value.trim()
  if (!candidate) return false
  const timestamp = Date.parse(candidate)
  return Number.isFinite(timestamp)
}

function detectColumnKind(rows: Array<Record<string, unknown>>, key: string): ColumnKind {
  const values = rows
    .map((row) => row[key])
    .filter((value) => value !== null && value !== undefined && value !== "")

  if (values.length === 0) return "category"

  const numericCount = values.filter((value) => parseNumericValue(value) !== null).length
  if (numericCount === values.length) return "numeric"

  const temporalCount = values.filter((value) => isLikelyTemporalValue(value)).length
  if (temporalCount >= Math.max(2, Math.ceil(values.length * 0.7))) return "temporal"

  return "category"
}

function getAllColumns(rows: Array<Record<string, unknown>>): string[] {
  return Array.from(
    rows.reduce((columns, row) => {
      Object.keys(row).forEach((key) => columns.add(key))
      return columns
    }, new Set<string>())
  )
}

function buildAnalyticsConfig(rows: Array<Record<string, unknown>>): AnalyticsConfig | null {
  const columns = getAllColumns(rows)
  if (columns.length < 2) return null

  const metadata: AnalyticsColumnMeta[] = columns.map((key) => ({
    key,
    kind: detectColumnKind(rows, key),
  }))

  const valueColumns = metadata.filter((column) => column.kind === "numeric").map((column) => column.key)
  if (valueColumns.length === 0) return null

  const labelColumn =
    metadata.find((column) => column.kind === "temporal")?.key ??
    metadata.find((column) => column.kind === "category")?.key ??
    metadata.find((column) => column.key !== valueColumns[0])?.key

  if (!labelColumn) return null

  const labelKind = metadata.find((column) => column.key === labelColumn)?.kind ?? "category"

  let recommendedChart: ChartType = "bar"
  if (labelKind === "temporal") {
    recommendedChart = "line"
  } else if (
    valueColumns.length === 1 &&
    rows.length <= 8 &&
    rows.every((row) => {
      const numericValue = parseNumericValue(row[valueColumns[0]])
      return numericValue !== null && numericValue >= 0
    })
  ) {
    recommendedChart = "pie"
  }

  return {
    labelKey: labelColumn,
    valueKeys: valueColumns.slice(0, 3),
    recommendedChart,
  }
}

function buildChartRows(rows: Array<Record<string, unknown>>, config: AnalyticsConfig) {
  return rows
    .map((row) => {
      const label = formatDisplayValue(row[config.labelKey])
      const values = config.valueKeys.reduce<Record<string, number>>((accumulator, key) => {
        const numericValue = parseNumericValue(row[key])
        if (numericValue !== null) {
          accumulator[key] = numericValue
        }
        return accumulator
      }, {})

      return { label, ...values } as Record<string, string | number>
    })
    .filter((row) => config.valueKeys.some((key) => typeof row[key] === "number"))
}

function buildCsv(rows: Array<Record<string, unknown>>): string {
  const columns = getAllColumns(rows)
  const header = columns.join(",")
  const body = rows.map((row) =>
    columns
      .map((column) => `"${formatDisplayValue(row[column]).replaceAll('"', '""')}"`)
      .join(",")
  )

  return [header, ...body].join("\n")
}

function buildExcelHtml(rows: Array<Record<string, unknown>>, title: string): string {
  const columns = getAllColumns(rows)
  const headCells = columns.map((column) => `<th>${escapeHtml(column)}</th>`).join("")
  const bodyRows = rows
    .map((row) => {
      const cells = columns
        .map((column) => `<td>${escapeHtml(formatDisplayValue(row[column]))}</td>`)
        .join("")
      return `<tr>${cells}</tr>`
    })
    .join("")

  return `
    <html>
      <head>
        <meta charset="utf-8" />
        <style>
          body { font-family: Arial, sans-serif; padding: 24px; }
          h1 { margin-bottom: 16px; }
          table { border-collapse: collapse; width: 100%; }
          th, td { border: 1px solid #d1d5db; padding: 8px 10px; text-align: left; }
          th { background: #eff6ff; }
        </style>
      </head>
      <body>
        <h1>${escapeHtml(title)}</h1>
        <table>
          <thead><tr>${headCells}</tr></thead>
          <tbody>${bodyRows}</tbody>
        </table>
      </body>
    </html>
  `
}

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
}

function triggerDownload(content: BlobPart, mimeType: string, filename: string) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const link = document.createElement("a")
  link.href = url
  link.download = filename
  link.click()
  URL.revokeObjectURL(url)
}

function renderChart(
  chartType: ChartType,
  chartRows: Array<Record<string, unknown>>,
  config: AnalyticsConfig
) {
  if (chartType === "pie") {
    const pieData = chartRows.map((row) => ({
      name: String(row.label),
      value: Number(row[config.valueKeys[0]] ?? 0),
    }))

    return (
      <ResponsiveContainer width="100%" height={320}>
        <PieChart>
          <Pie data={pieData} dataKey="value" nameKey="name" outerRadius={110} innerRadius={48} paddingAngle={3}>
            {pieData.map((entry, index) => (
              <Cell key={`${entry.name}-${index}`} fill={CHART_COLORS[index % CHART_COLORS.length]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    )
  }

  if (chartType === "line") {
    return (
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={chartRows}>
          <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" />
          <XAxis dataKey="label" stroke="#64748b" />
          <YAxis stroke="#64748b" />
          <Tooltip />
          <Legend />
          {config.valueKeys.map((key, index) => (
            <Line
              key={key}
              type="monotone"
              dataKey={key}
              stroke={CHART_COLORS[index % CHART_COLORS.length]}
              strokeWidth={3}
              activeDot={{ r: 6 }}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={320}>
      <BarChart data={chartRows}>
        <CartesianGrid strokeDasharray="3 3" stroke="#cbd5e1" />
        <XAxis dataKey="label" stroke="#64748b" />
        <YAxis stroke="#64748b" />
        <Tooltip />
        <Legend />
        {config.valueKeys.map((key, index) => (
          <Bar key={key} dataKey={key} radius={[8, 8, 0, 0]} fill={CHART_COLORS[index % CHART_COLORS.length]} />
        ))}
      </BarChart>
    </ResponsiveContainer>
  )
}

export function QueryAnalyticsPanel({ rows, query, title }: QueryAnalyticsPanelProps) {
  const analyticsConfig = useMemo(() => buildAnalyticsConfig(rows), [rows])
  const chartRows = useMemo(
    () => (analyticsConfig ? buildChartRows(rows, analyticsConfig) : []),
    [analyticsConfig, rows]
  )
  const [chartType, setChartType] = useState<ChartType>("bar")

  useEffect(() => {
    if (analyticsConfig) {
      setChartType(analyticsConfig.recommendedChart)
    }
  }, [analyticsConfig])

  if (!analyticsConfig || chartRows.length === 0) {
    return null
  }

  const exportNameBase = (title || "query-results")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")

  const handleCsvExport = () => {
    triggerDownload(buildCsv(rows), "text/csv;charset=utf-8;", `${exportNameBase || "query-results"}.csv`)
  }

  const handleExcelExport = () => {
    triggerDownload(
      buildExcelHtml(rows, title || "Query Results"),
      "application/vnd.ms-excel;charset=utf-8;",
      `${exportNameBase || "query-results"}.xls`
    )
  }

  const handlePdfExport = () => {
    const printWindow = window.open("", "_blank", "width=1200,height=900")
    if (!printWindow) return

    const previewQuery = query ? `<pre>${escapeHtml(query)}</pre>` : ""
    const tableHtml = buildExcelHtml(rows, title || "Query Results")

    printWindow.document.write(`
      <html>
        <head>
          <title>${escapeHtml(title || "Query Results")}</title>
          <style>
            body { font-family: Arial, sans-serif; padding: 24px; color: #0f172a; }
            h1 { margin-bottom: 8px; }
            p { color: #475569; margin-bottom: 20px; }
            pre {
              white-space: pre-wrap;
              background: #f8fafc;
              border: 1px solid #e2e8f0;
              border-radius: 12px;
              padding: 16px;
              margin-bottom: 20px;
            }
          </style>
        </head>
        <body>
          <h1>${escapeHtml(title || "Query Results")}</h1>
          <p>Use your browser's Save as PDF option to export this report.</p>
          ${previewQuery}
          ${tableHtml}
        </body>
      </html>
    `)
    printWindow.document.close()
    printWindow.focus()
    printWindow.print()
  }

  return (
    <Card className="mb-6 border border-slate-200 bg-[linear-gradient(135deg,rgba(239,246,255,0.95),rgba(255,255,255,0.98))] shadow-sm dark:border-slate-700 dark:bg-[linear-gradient(135deg,rgba(15,23,42,0.95),rgba(2,6,23,0.98))]">
      <CardHeader className="pb-4">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-blue-600 dark:text-cyan-300" />
              <CardTitle className="text-lg text-slate-900 dark:text-slate-100">Analytics Layer</CardTitle>
            </div>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Auto-generated visualization from your latest query results.
            </p>
          </div>

          <div className="flex flex-wrap gap-2">
            {([
              { type: "bar", label: "Bar", icon: BarChart3 },
              { type: "line", label: "Line", icon: LineChartIcon },
              { type: "pie", label: "Pie", icon: PieChartIcon },
            ] as Array<{ type: ChartType; label: string; icon: typeof BarChart3 }>).map(({ type, label, icon: Icon }) => (
              <Button
                key={type}
                type="button"
                size="sm"
                variant={chartType === type ? "default" : "outline"}
                className={cn(
                  "gap-2",
                  chartType === type
                    ? "bg-blue-600 text-white hover:bg-blue-700 dark:bg-cyan-500 dark:text-slate-950"
                    : "border-slate-300 bg-white/80 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                )}
                onClick={() => setChartType(type)}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Button>
            ))}
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-5">
        <div className="grid gap-3 md:grid-cols-3">
          <div className="rounded-2xl border border-slate-200 bg-white/90 p-4 dark:border-slate-700 dark:bg-slate-950/70">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500 dark:text-slate-400">Dimension</p>
            <p className="mt-2 text-sm font-semibold text-slate-900 dark:text-slate-100">{analyticsConfig.labelKey}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white/90 p-4 dark:border-slate-700 dark:bg-slate-950/70">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500 dark:text-slate-400">Metrics</p>
            <p className="mt-2 text-sm font-semibold text-slate-900 dark:text-slate-100">{analyticsConfig.valueKeys.join(", ")}</p>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white/90 p-4 dark:border-slate-700 dark:bg-slate-950/70">
            <p className="text-xs uppercase tracking-[0.2em] text-slate-500 dark:text-slate-400">Auto Insight</p>
            <p className="mt-2 text-sm font-semibold capitalize text-slate-900 dark:text-slate-100">{analyticsConfig.recommendedChart} chart selected</p>
          </div>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white/95 p-4 dark:border-slate-700 dark:bg-slate-950/80">
          {renderChart(chartType, chartRows, analyticsConfig)}
        </div>

        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="gap-2 border-slate-300 bg-white/80 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            onClick={handleCsvExport}
          >
            <Download className="h-4 w-4" />
            CSV
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="gap-2 border-slate-300 bg-white/80 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            onClick={handleExcelExport}
          >
            <FileSpreadsheet className="h-4 w-4" />
            Excel
          </Button>
          <Button
            type="button"
            size="sm"
            variant="outline"
            className="gap-2 border-slate-300 bg-white/80 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            onClick={handlePdfExport}
          >
            <FileDown className="h-4 w-4" />
            PDF
          </Button>
        </div>

        <div className="rounded-2xl border border-dashed border-slate-300 bg-white/70 px-4 py-3 text-xs text-slate-600 dark:border-slate-700 dark:bg-slate-900/60 dark:text-slate-400">
          <div className="flex items-center gap-2 font-medium text-slate-700 dark:text-slate-200">
            <FileText className="h-4 w-4" />
            Export summary
          </div>
          <p className="mt-1">
            CSV and Excel download directly. PDF opens a print-ready report so you can save it as a PDF from the browser.
          </p>
        </div>
      </CardContent>
    </Card>
  )
}
