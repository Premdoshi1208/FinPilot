import { Landmark } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";

export function BankConnect() {
  return (
    <Card className="h-fit">
      <CardHeader title="Connect Bank Account" />
      <CardBody>
        <div className="flex size-10 items-center justify-center rounded-md border border-border bg-elevated">
          <Landmark className="size-4 text-secondary" strokeWidth={1.75} aria-hidden="true" />
        </div>
        <p className="mt-4 text-[13px] leading-relaxed text-secondary">
          Secure bank connectivity will be available through a financial-data provider
          integration.
        </p>
        <Button className="mt-5 w-full" disabled aria-disabled="true">
          Connect Bank
        </Button>
        <p className="mt-2 text-center text-[12px] text-muted">
          Coming with API integration
        </p>
      </CardBody>
    </Card>
  );
}
