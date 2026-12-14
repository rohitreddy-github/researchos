import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Dialog } from "@/components/ui/Dialog";
import { Field, Input, Textarea } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { useAction } from "@/lib/queries";
import type { PaperDetail } from "@/lib/types";

const FIELDS = [
  ["title", "Title", "text"],
  ["authors", "Authors, separated by commas", "text"],
  ["year", "Year", "number"],
  ["journal", "Journal", "text"],
  ["conference", "Conference", "text"],
  ["doi", "DOI", "text"],
  ["keywords", "Keywords, separated by commas", "text"],
] as const;

type Key = (typeof FIELDS)[number][0] | "abstract";

export function EditPaper({
  paper,
  open,
  onOpenChange,
}: {
  paper: PaperDetail;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}) {
  const [changes, setChanges] = useState<Partial<Record<Key, string>>>({});
  const save = useAction(
    () =>
      api.patch(`/papers/${paper.id}`, {
        ...changes,
        ...(changes.year !== undefined && { year: Number(changes.year) || null }),
      }),
    {
      touches: ["papers", "dashboard"],
      success: "Details saved",
      onSuccess: () => {
        setChanges({});
        onOpenChange(false);
      },
    },
  );
  const bind = (key: Key) => ({
    value: changes[key] ?? String(paper[key] ?? ""),
    onChange: (e: { target: { value: string } }) =>
      setChanges((old) => ({ ...old, [key]: e.target.value })),
  });

  return (
    <Dialog
      open={open}
      onOpenChange={onOpenChange}
      title="Edit details"
      description="Processing the paper again keeps what you enter here."
      className="max-w-xl"
    >
      <form
        className="space-y-4"
        onSubmit={(e: FormEvent) => {
          e.preventDefault();
          save.mutate();
        }}
      >
        {FIELDS.map(([key, label, type]) => (
          <Field key={key} label={label}>
            {(props) => (
              <Input type={type} required={key === "title"} {...props} {...bind(key)} />
            )}
          </Field>
        ))}
        <Field label="Abstract">
          {(props) => <Textarea rows={6} {...props} {...bind("abstract")} />}
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button
            type="submit"
            variant="primary"
            busy={save.isPending}
            disabled={!Object.keys(changes).length}
          >
            Save changes
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
