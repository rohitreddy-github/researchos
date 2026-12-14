import { useState, type FormEvent } from "react";
import { Button } from "./ui/Button";
import { Dialog } from "./ui/Dialog";
import { Field, Input, Textarea } from "./ui/Form";

export interface Named {
  name: string;
  description: string | null;
}

/** Create or rename something that has a name and a description. */
export function NameDialog({
  open,
  onOpenChange,
  title,
  action,
  initial,
  busy,
  onSave,
}: {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  action: string;
  initial?: Named;
  busy: boolean;
  onSave: (values: Named) => void;
}) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange} title={title}>
      {/* Mounted with the dialog, so every opening starts from the current values. */}
      <NameForm
        initial={initial}
        action={action}
        busy={busy}
        onSave={onSave}
        onCancel={() => onOpenChange(false)}
      />
    </Dialog>
  );
}

function NameForm({
  initial,
  action,
  busy,
  onSave,
  onCancel,
}: {
  initial?: Named;
  action: string;
  busy: boolean;
  onSave: (values: Named) => void;
  onCancel: () => void;
}) {
  const [name, setName] = useState(initial?.name ?? "");
  const [description, setDescription] = useState(initial?.description ?? "");
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (name.trim()) {
      onSave({ name: name.trim(), description: description.trim() || null });
    }
  };
  return (
    <form onSubmit={submit} className="space-y-4">
      <Field label="Name">
        {(props) => (
          <Input
            {...props}
            autoFocus
            required
            maxLength={120}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
        )}
      </Field>
      <Field label="Description (optional)">
        {(props) => (
          <Textarea
            {...props}
            maxLength={1000}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        )}
      </Field>
      <div className="flex justify-end gap-2">
        <Button onClick={onCancel}>Cancel</Button>
        <Button type="submit" variant="primary" busy={busy} disabled={!name.trim()}>
          {action}
        </Button>
      </div>
    </form>
  );
}
