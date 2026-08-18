"use client";

import { PageHeader } from "@/components/layout/page-header";
import { AccountBalances, BankConnect } from "@/components/data/account-balances";
import { CsvImport } from "@/components/data/csv-import";

export function DataView() {
  return (
    <>
      <PageHeader
        title="Financial Data"
        description="Import activity and supply account balances FinPilot should treat as known."
      />
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[minmax(0,1.35fr)_minmax(20rem,0.85fr)]">
        <CsvImport />
        <div className="space-y-4">
          <AccountBalances />
          <BankConnect />
        </div>
      </div>
    </>
  );
}
