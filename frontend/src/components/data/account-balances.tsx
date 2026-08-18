"use client";

import { useState } from "react";
import { Landmark } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { endpoints, isApiError, type Account } from "@/lib/api";
import { useQuery } from "@/hooks/use-query";
import { useDataStatusContext } from "@/components/providers/data-status-provider";
import { formatMetric } from "@/lib/format";

export function AccountBalances() {
  const { refetch: refetchStatus, datasetEpoch } = useDataStatusContext();
  const query = useQuery((signal) => endpoints.accounts({ signal }), [datasetEpoch]);
  const accounts = query.data ?? [];

  return (
    <Card className="h-fit">
      <CardHeader
        title="Account balances"
        description="Balances allow FinPilot to calculate net worth, available cash, and affordability. They are optional and never inferred from transactions."
      />
      <CardBody className="space-y-4">
        {query.loading ? (
          <p className="text-[13px] text-muted">Loading accounts…</p>
        ) : query.error ? (
          <p className="text-[13px] text-negative">{query.error.message}</p>
        ) : accounts.length === 0 ? (
          <p className="text-[13px] leading-relaxed text-secondary">
            Accounts appear here after a CSV import includes an account column.
          </p>
        ) : (
          accounts.map((account) => (
            <AccountBalanceForm
              key={account.id}
              account={account}
              onSaved={() => {
                query.refetch();
                refetchStatus();
              }}
            />
          ))
        )}
      </CardBody>
    </Card>
  );
}

function AccountBalanceForm({
  account,
  onSaved,
}: {
  account: Account;
  onSaved: () => void;
}) {
  const [current, setCurrent] = useState(toInput(account.currentBalance));
  const [available, setAvailable] = useState(toInput(account.availableBalance));
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function save() {
    setSaving(true);
    setMessage(null);
    try {
      await endpoints.updateAccount(account.id, {
        currentBalance: parseOptionalNumber(current),
        availableBalance: parseOptionalNumber(available),
        balanceAsOf: new Date().toISOString().slice(0, 10),
      });
      setMessage("Balance saved.");
      onSaved();
    } catch (reason) {
      setMessage(isApiError(reason) ? reason.message : "Unable to save this balance.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="rounded-md border border-border p-3">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[13px] font-medium">{account.name}</p>
          <p className="text-[12px] text-muted">
            {account.currentBalance == null ? "No balance supplied" : formatMetric(account.currentBalance, account.currency)}
          </p>
        </div>
      </div>
      <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2">
        <Input
          id={`${account.id}-current`}
          label="Current balance"
          inputMode="decimal"
          value={current}
          onChange={(event) => setCurrent(event.target.value)}
        />
        <Input
          id={`${account.id}-available`}
          label="Available balance"
          inputMode="decimal"
          value={available}
          onChange={(event) => setAvailable(event.target.value)}
        />
      </div>
      <Button className="mt-3" size="sm" disabled={saving} onClick={() => void save()}>
        {saving ? "Saving…" : "Save balances"}
      </Button>
      {message ? <p className="mt-2 text-[12px] text-secondary">{message}</p> : null}
    </div>
  );
}

export function BankConnect() {
  return (
    <Card className="h-fit">
      <CardHeader title="Bank connectivity" />
      <CardBody>
        <div className="flex size-10 items-center justify-center rounded-md border border-border bg-elevated">
          <Landmark className="size-4 text-secondary" strokeWidth={1.75} aria-hidden="true" />
        </div>
        <p className="mt-4 text-[13px] leading-relaxed text-secondary">
          Direct bank sync is not part of this build. Import a CSV and supply account
          balances when you know them.
        </p>
        <Button className="mt-5 w-full" disabled aria-disabled="true">
          Connect Bank
        </Button>
        <p className="mt-2 text-center text-[12px] text-muted">
          Not available in this build
        </p>
      </CardBody>
    </Card>
  );
}

function toInput(value: number | null | undefined): string {
  return value == null ? "" : String(value);
}

function parseOptionalNumber(value: string): number | null {
  const trimmed = value.trim();
  if (!trimmed) return null;
  const parsed = Number(trimmed.replace(/,/g, ""));
  return Number.isFinite(parsed) ? parsed : null;
}
