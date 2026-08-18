import { Select } from "@/components/ui/select";
import { CSV_TARGET_FIELDS, type CsvTargetFieldId } from "@/lib/constants";

export function ColumnMapping({
  headers,
  mapping,
  onChange,
}: {
  headers: string[];
  mapping: Record<CsvTargetFieldId, string>;
  onChange: (field: CsvTargetFieldId, value: string) => void;
}) {
  return (
    <fieldset>
      <legend className="text-[13px] font-medium text-foreground">Column mapping</legend>
      <p className="mt-1 text-[12px] text-muted">
        Map source columns to FinPilot fields. Bank exports do not need identical header names.
      </p>
      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2">
        {CSV_TARGET_FIELDS.map((field) => (
          <Select
            key={field.id}
            id={`map-${field.id}`}
            label={field.label}
            value={mapping[field.id]}
            onChange={(event) => onChange(field.id, event.target.value)}
          >
            <option value="">Not mapped</option>
            {headers.map((header) => (
              <option key={header} value={header}>
                {header}
              </option>
            ))}
          </Select>
        ))}
      </div>
    </fieldset>
  );
}
