"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ListFilter, Search } from "lucide-react";
import { PageHeader } from "@/components/layout/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { TableSkeleton } from "@/components/ui/skeleton";
import { ErrorState } from "@/components/ui/error-state";
import { TransactionTable } from "@/components/transactions/transaction-table";
import { useTransactions } from "@/hooks/use-transactions";
import { apiErrorCopy, endpoints, type TransactionQuery } from "@/lib/api";
import { useQuery } from "@/hooks/use-query";

export function TransactionsView() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [accountId, setAccountId] = useState("all");
  const [range, setRange] = useState("all");
  const [showMore, setShowMore] = useState(false);
  const [status, setStatus] = useState<TransactionQuery["status"]>("all");
  const [page, setPage] = useState(1);

  const query = useMemo<TransactionQuery>(() => {
    const next: TransactionQuery = {
      search: search.trim() || undefined,
      category: category === "all" ? undefined : category,
      accountId: accountId === "all" ? undefined : accountId,
      status,
      page,
      pageSize: 25,
    };
    if (range === "30") {
      next.from = daysAgoIso(30);
    } else if (range === "90") {
      next.from = daysAgoIso(90);
    }
    return next;
  }, [search, category, accountId, range, status, page]);

  const { data, loading, error, refetch } = useTransactions(query);
  const catalog = useTransactions({ pageSize: 100 });
  const accountsQuery = useQuery((signal) => endpoints.accounts({ signal }), []);
  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const pageSize = data?.pageSize ?? 25;
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  const categories = [
    ...new Set((catalog.data?.items ?? items).map((item) => item.category).filter(isString)),
  ];
  const accounts = uniqueBy(
    (accountsQuery.data ?? [])
      .map((item) => ({ id: item.id, name: item.name }))
      .concat(
        items
          .map((item) =>
            item.accountName ? { id: item.accountId, name: item.accountName } : null,
          )
          .filter((value): value is { id: string; name: string } => value !== null),
      ),
    (item) => item.id,
  );

  return (
    <>
      <PageHeader
        title="Transactions"
        description="Search, filter, and inspect financial activity across connected accounts."
      />

      <Card>
        <div className="flex flex-col gap-3 border-b border-border p-4 lg:flex-row lg:items-center">
          <div className="relative min-w-0 flex-1">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted"
              strokeWidth={1.75}
              aria-hidden="true"
            />
            <Input
              id="transaction-search"
              aria-label="Search transactions"
              placeholder="Search transactions..."
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setPage(1);
              }}
              className="pl-9"
            />
          </div>
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:w-auto">
            <Select
              id="category-filter"
              aria-label="All Categories"
              value={category}
              onChange={(event) => {
                setCategory(event.target.value);
                setPage(1);
              }}
            >
              <option value="all">All Categories</option>
              {categories.map((item) => (
                <option key={item} value={item}>
                  {item}
                </option>
              ))}
            </Select>
            <Select
              id="account-filter"
              aria-label="All Accounts"
              value={accountId}
              onChange={(event) => {
                setAccountId(event.target.value);
                setPage(1);
              }}
            >
              <option value="all">All Accounts</option>
              {accounts.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </Select>
            <Select
              id="date-filter"
              aria-label="Date"
              value={range}
              onChange={(event) => {
                setRange(event.target.value);
                setPage(1);
              }}
            >
              <option value="all">Date</option>
              <option value="30">Last 30 days</option>
              <option value="90">Last 90 days</option>
            </Select>
            <Button
              type="button"
              onClick={() => setShowMore((value) => !value)}
              aria-expanded={showMore}
            >
              <ListFilter className="size-3.5" strokeWidth={1.75} aria-hidden="true" />
              More Filters
            </Button>
          </div>
        </div>

        {showMore ? (
          <div className="border-b border-border px-4 py-3">
            <Select
              id="status-filter"
              label="Status"
              aria-label="Status"
              value={status}
              onChange={(event) => {
                setStatus(event.target.value as TransactionQuery["status"]);
                setPage(1);
              }}
              className="max-w-xs"
            >
              <option value="all">All statuses</option>
              <option value="posted">Posted</option>
              <option value="pending">Pending</option>
              <option value="cleared">Cleared</option>
            </Select>
          </div>
        ) : null}

        {loading ? (
          <TableSkeleton />
        ) : error ? (
          <ErrorState
            title={apiErrorCopy(error).title}
            description={apiErrorCopy(error).description}
            onRetry={refetch}
          />
        ) : items.length === 0 ? (
          <EmptyState
            className="py-16"
            title={total === 0 && !search && category === "all" ? "No transactions yet" : "No matching transactions"}
            description={
              total === 0 && !search && category === "all"
                ? "Import financial activity to begin analyzing your spending and cash flow."
                : "Try a different search or filter."
            }
            action={
              total === 0 && !search && category === "all" ? (
                <Link
                  href="/data"
                  className="inline-flex h-9 items-center rounded-md bg-accent px-3.5 text-[13px] font-medium text-white hover:bg-accent-hover"
                >
                  Import Data
                </Link>
              ) : undefined
            }
          />
        ) : (
          <>
            <TransactionTable transactions={items} />
            <div className="flex items-center justify-between gap-3 border-t border-border px-5 py-3 text-[12px] text-secondary">
              <p>
                {total} transactions · page {page} of {pageCount}
              </p>
              <div className="flex gap-2">
                <Button size="sm" disabled={page <= 1} onClick={() => setPage((value) => value - 1)}>
                  Previous
                </Button>
                <Button
                  size="sm"
                  disabled={page >= pageCount}
                  onClick={() => setPage((value) => value + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </Card>
    </>
  );
}

function daysAgoIso(days: number): string {
  const date = new Date();
  date.setDate(date.getDate() - days);
  return date.toISOString().slice(0, 10);
}

function isString(value: string | undefined): value is string {
  return Boolean(value);
}

function uniqueBy<T>(items: T[], keyFn: (item: T) => string): T[] {
  const seen = new Set<string>();
  const result: T[] = [];
  for (const item of items) {
    const key = keyFn(item);
    if (seen.has(key)) continue;
    seen.add(key);
    result.push(item);
  }
  return result;
}
