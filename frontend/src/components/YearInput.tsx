import { Input } from "./ui/Form";

/** Applies a year once it is complete, not while it is being typed. */
export function YearInput({
  label,
  value,
  set,
}: {
  label: string;
  value: string | undefined;
  set: (value: string) => void;
}) {
  return (
    <Input
      key={value ?? ""}
      type="number"
      inputMode="numeric"
      aria-label={label}
      placeholder={label}
      min={1500}
      max={2100}
      defaultValue={value}
      className="w-28"
      onChange={(e) => {
        const year = e.target.value;
        if (year === "" || /^\d{4}$/.test(year)) set(year);
      }}
    />
  );
}
