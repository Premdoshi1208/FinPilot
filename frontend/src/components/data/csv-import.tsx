"use client";

import { useCallback, useMemo, useState } from "react";
import Link from "next/link";
import Papa from "papaparse";
import { FileSpreadsheet, Upload } from "lucide-react";
import { ColumnMapping } from "@/components/data/column-mapping";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Dialog } from "@/components/ui/dialog";
import { cn } from "@/lib/cn";
import { endpoints, isApiError, type CsvImportMode, type CsvImportResult } from "@/lib/api";
import {
  CSV_TARGET_FIELDS,
  type CsvTargetFieldId,
} from "@/lib/constants";
import { formatBytes } from "@/lib/format";

type CsvPreview = {
  file: File;
  fileName: string;
  fileSize: number;
  headers: string[];
  rows: string[][];
};

const MAX_CSV_BYTES = 5 * 1024 * 1024;

const FIELD_PATTERNS: Record<CsvTargetFieldId, RegExp> = {
  date: /date|posted|time/i,
  merchant: /desc|merchant|name|payee|narration|memo/i,
  amount: /amount|value|sum|debit|credit/i,
  account: /account|acct|wallet|source/i,
  category: /categor|type|class/i,
};

export function CsvImport() {
  const { notifyDatasetChanged } = useDataStatusContext();
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<CsvImportResult | null>(null);
  const [uploading, setUploading] = useState(false);
  const [mode, setMode] = useState<CsvImportMode>("append");
  const [preserveBalances, setPreserveBalances] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [preview, setPreview] = useState<CsvPreview | null>(null);
  const [mapping, setMapping] = useState<Record<CsvTargetFieldId, string>>({
    date: "",
    merchant: "",
    amount: "",
    account: "",
    category: "",
  });

  const parseFile = useCallback((file: File) => {
    setError(null);
    setResult(null);
    if (!file.name.toLowerCase().endsWith(".csv")) {
      setPreview(null);
      setError("Please choose a .csv file.");
      return;
    }
    if (file.size > MAX_CSV_BYTES) {
      setPreview(null);
      setError("CSV files must be 5MB or smaller.");
      return;
    }

    Papa.parse<string[]>(file, {
      skipEmptyLines: true,
      preview: 6,
      complete(results) {
        const rows = results.data.filter((row) => row.some((cell) => cell.trim() !== ""));
        if (rows.length === 0) {
          setPreview(null);
          setError("The CSV file is empty or could not be read.");
          return;
        }
        const headers = rows[0].map((cell) => cell.trim());
        if (headers.every((header) => header === "")) {
          setPreview(null);
          setError("The CSV header row could not be detected.");
          return;
        }
        const body = rows.slice(1);
        setPreview({
          file,
          fileName: file.name,
          fileSize: file.size,
          headers,
          rows: body,
        });
        setMapping(guessMapping(headers));
      },
      error() {
        setPreview(null);
        setError("The CSV file could not be parsed.");
      },
    });
  }, []);

  const onFiles = useCallback(
    (files: FileList | null) => {
      const file = files?.[0];
      if (file) parseFile(file);
    },
    [parseFile],
  );

  const mappedPreview = useMemo(() => {
    if (!preview) return [];
    return preview.rows.slice(0, 5).map((row) => {
      const record: Record<CsvTargetFieldId, string> = {
        date: "",
        merchant: "",
        amount: "",
        account: "",
        category: "",
      };
      for (const field of CSV_TARGET_FIELDS) {
        const header = mapping[field.id];
        const index = preview.headers.indexOf(header);
        record[field.id] = index >= 0 ? (row[index] ?? "") : "";
      }
      return record;
    });
  }, [mapping, preview]);

  const canImport = Boolean(mapping.date && mapping.merchant && mapping.amount && preview && !uploading);

  async function importFile() {
    if (!preview || !canImport) return;
    setUploading(true);
    setError(null);
    setResult(null);
    try {
      const imported = await endpoints.importCsv(
        preview.file,
        {
          date: mapping.date,
          merchant: mapping.merchant,
          amount: mapping.amount,
          account: mapping.account || undefined,
          category: mapping.category || undefined,
        },
        { mode, preserveBalances: mode === "replace" ? preserveBalances : false },
      );
      setResult(imported);
      setConfirmOpen(false);
      if (imported.errors.length > 0) {
        setError(imported.errors.slice(0, 5).map((item) => `Row ${item.row}: ${item.message}`).join(" "));
      }
      notifyDatasetChanged();
    } catch (reason) {
      setResult(null);
      setConfirmOpen(false);
      const fallback =
        mode === "replace"
          ? "The CSV could not be imported. Existing financial data was not changed."
          : "The CSV could not be imported.";
      setError(isApiError(reason) ? reason.message : fallback);
    } finally {
      setUploading(false);
    }
  }

  function onImportClick() {
    if (!canImport) return;
    if (mode === "replace") {
      setConfirmOpen(true);
      return;
    }
    void importFile();
  }

  return (
    <Card>
      <CardHeader
        title="CSV import"
        description="Select a file, choose how it should be applied, map columns, then import. Required fields: date, merchant, and amount."
      />
      <CardBody className="space-y-4">
        <ol className="grid grid-cols-2 gap-2 text-[11px] text-muted sm:grid-cols-3 lg:grid-cols-6">
          {["Select CSV", "Preview", "Map columns", "Choose mode", "Import", "Review result"].map((step, index) => (
            <li key={step} className="rounded-md border border-border bg-elevated px-2 py-1.5">
              <span className="font-medium text-secondary">{index + 1}. </span>
              {step}
            </li>
          ))}
        </ol>
        <div
          onDragEnter={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragOver={(event) => {
            event.preventDefault();
            setDragActive(true);
          }}
          onDragLeave={(event) => {
            event.preventDefault();
            setDragActive(false);
          }}
          onDrop={(event) => {
            event.preventDefault();
            setDragActive(false);
            onFiles(event.dataTransfer.files);
          }}
          className={cn(
            "flex flex-col items-center justify-center rounded-md border border-dashed px-4 py-10 text-center transition-colors",
            dragActive ? "border-accent bg-[var(--info-muted)]" : "border-strong bg-elevated",
          )}
        >
          <Upload className="size-5 text-secondary" strokeWidth={1.75} aria-hidden="true" />
          <p className="mt-3 text-[14px] font-medium">Drop a CSV file here</p>
          <p className="mt-1 text-[12px] text-muted">Required fields: date, merchant, amount. 5MB maximum.</p>
          <label className="mt-4 inline-flex h-9 cursor-pointer items-center rounded-md border border-border bg-card px-3.5 text-[13px] font-medium hover:bg-card-hover">
            Select CSV
            <input
              type="file"
              accept=".csv,text/csv"
              className="sr-only"
              onChange={(event) => {
                onFiles(event.target.files);
                event.target.value = "";
              }}
            />
          </label>
        </div>

        {error ? (
          <p className="text-[13px] text-negative" role="alert">
            {error}
          </p>
        ) : null}
        {result ? <ImportResultPanel result={result} /> : null}

        <fieldset>
          <legend className="text-[12px] font-medium text-secondary">Import mode</legend>
          <div className="mt-2 grid grid-cols-1 gap-2 sm:grid-cols-2">
            <ImportModeOption
              checked={mode === "append"}
              title="Add to existing data"
              description="Keep current activity and import only new transactions."
              onSelect={() => {
                setMode("append");
                setPreserveBalances(false);
              }}
            />
            <ImportModeOption
              checked={mode === "replace"}
              title="Replace existing data"
              description="Remove existing imported financial activity and start fresh with this CSV."
              tone="warning"
              onSelect={() => setMode("replace")}
            />
          </div>
        </fieldset>

        {mode === "replace" ? (
          <div className="rounded-md border border-[color:color-mix(in_srgb,var(--negative)_28%,var(--border-subtle))] bg-negative-muted px-4 py-3">
            <p className="text-[13px] font-medium text-negative">Replace existing financial data?</p>
            <p className="mt-1 text-[12px] leading-relaxed text-secondary">
              This will remove existing transactions, generated insights, and agent run history
              before importing this CSV. This action cannot be undone.
            </p>
            <label className="mt-3 flex items-start gap-2 text-[12px] text-secondary">
              <input
                type="checkbox"
                className="mt-0.5"
                checked={preserveBalances}
                onChange={(event) => setPreserveBalances(event.target.checked)}
              />
              <span>Preserve matching account balances</span>
            </label>
          </div>
        ) : null}

        {preview ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2 text-[13px]">
              <FileSpreadsheet className="size-4 text-secondary" strokeWidth={1.75} aria-hidden="true" />
              <span className="font-medium">{preview.fileName}</span>
              <Badge>{formatBytes(preview.fileSize)}</Badge>
              <Badge>{preview.headers.length} columns</Badge>
              <Badge>{preview.rows.length} preview rows</Badge>
            </div>

            <ColumnMapping
              headers={preview.headers}
              mapping={mapping}
              onChange={(field, value) =>
                setMapping((current) => ({ ...current, [field]: value }))
              }
            />

            {mappedPreview.length > 0 ? (
              <div className="overflow-x-auto rounded-md border border-border">
                <table className="min-w-[640px] w-full text-left">
                  <thead className="bg-elevated">
                    <tr>
                      {CSV_TARGET_FIELDS.map((field) => (
                        <th
                          key={field.id}
                          className="px-3 py-2 text-[11px] font-medium uppercase tracking-[0.08em] text-muted"
                        >
                          {field.label}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {mappedPreview.map((row, index) => (
                      <tr key={index} className="border-t border-border">
                        {CSV_TARGET_FIELDS.map((field) => (
                          <td key={field.id} className="px-3 py-2 text-[12px] text-secondary">
                            {row[field.id] || "—"}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="text-[13px] text-muted">No data rows were found after the header.</p>
            )}

            <Button
              variant={mode === "replace" ? "danger" : "primary"}
              disabled={!canImport}
              onClick={onImportClick}
            >
              {uploading ? "Importing…" : mode === "replace" ? "Replace & Import" : "Import transactions"}
            </Button>
          </div>
        ) : null}
      </CardBody>

      <Dialog
        open={confirmOpen}
        title="Replace existing financial data?"
        onClose={() => {
          if (!uploading) setConfirmOpen(false);
        }}
      >
        <p className="mt-2 text-[13px] leading-relaxed text-secondary">
          This will delete:
        </p>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-[13px] text-secondary">
          <li>existing transactions</li>
          <li>generated financial insights</li>
          <li>agent analysis history</li>
        </ul>
        <p className="mt-3 text-[13px] leading-relaxed text-secondary">
          Then FinPilot will import the selected CSV as the new dataset.
        </p>
        <div className="mt-5 flex justify-end gap-2">
          <Button disabled={uploading} onClick={() => setConfirmOpen(false)}>
            Cancel
          </Button>
          <Button variant="danger" disabled={uploading} onClick={() => void importFile()}>
            {uploading ? "Replacing…" : "Replace & Import"}
          </Button>
        </div>
      </Dialog>
    </Card>
  );
}

function ImportModeOption({
  checked,
  title,
  description,
  onSelect,
  tone = "default",
}: {
  checked: boolean;
  title: string;
  description: string;
  onSelect: () => void;
  tone?: "default" | "warning";
}) {
  return (
    <label
      className={cn(
        "flex cursor-pointer gap-3 rounded-md border px-3 py-3 transition-colors",
        checked
          ? tone === "warning"
            ? "border-[color:color-mix(in_srgb,var(--negative)_35%,var(--border-subtle))] bg-negative-muted"
            : "border-accent bg-[var(--info-muted)]"
          : "border-border bg-card hover:bg-card-hover",
      )}
    >
      <input type="radio" name="import-mode" className="mt-1" checked={checked} onChange={onSelect} />
      <span>
        <span className="block text-[13px] font-medium text-foreground">{title}</span>
        <span className="mt-0.5 block text-[12px] leading-relaxed text-secondary">{description}</span>
      </span>
    </label>
  );
}

function ImportResultPanel({ result }: { result: CsvImportResult }) {
  if (result.mode === "replace") {
    return (
      <div className="rounded-md border border-border bg-elevated px-4 py-3" role="status">
        <p className="text-[13px] font-medium text-positive">Dataset replaced successfully</p>
        <dl className="mt-2 grid grid-cols-1 gap-1.5 text-[12px] sm:grid-cols-2">
          <ResultRow label="Imported" value={String(result.imported)} />
          <ResultRow label="Previous transactions" value={`${result.removedTransactions ?? 0} removed`} />
          <ResultRow label="Previous accounts" value={`${result.removedAccounts ?? 0} removed`} />
          <ResultRow label="Insights" value={result.clearedInsights ? `${result.clearedInsights} cleared` : "cleared"} />
          <ResultRow label="Agent history" value={result.clearedAgentRuns ? `${result.clearedAgentRuns} cleared` : "cleared"} />
        </dl>
        <p className="mt-3 text-[12px] leading-relaxed text-secondary">
          Run Financial Analysis to generate fresh insights for the new dataset.{" "}
          <Link href="/agents" className="font-medium text-accent hover:text-accent-hover">
            Open Agent Center
          </Link>
        </p>
      </div>
    );
  }

  return (
    <p className="text-[13px] text-positive" role="status">
      {`Imported: ${result.imported} · Skipped duplicates: ${result.skippedDuplicates} · Invalid rows: ${result.failed}`}
    </p>
  );
}

function ResultRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-3">
      <dt className="text-muted">{label}</dt>
      <dd className="tabular text-foreground">{value}</dd>
    </div>
  );
}

function guessMapping(headers: string[]): Record<CsvTargetFieldId, string> {
  const mapping: Record<CsvTargetFieldId, string> = {
    date: "",
    merchant: "",
    amount: "",
    account: "",
    category: "",
  };
  const used = new Set<string>();

  for (const field of CSV_TARGET_FIELDS) {
    const match = headers.find(
      (header) => !used.has(header) && FIELD_PATTERNS[field.id].test(header),
    );
    if (match) {
      mapping[field.id] = match;
      used.add(match);
    }
  }

  return mapping;
}
