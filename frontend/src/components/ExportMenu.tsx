import { Download } from "lucide-react";
import { toast } from "sonner";
import { download, errorMessage } from "@/lib/api";
import { Button } from "./ui/Button";
import { Menu, MenuItem } from "./ui/Menu";

const NAMES = { pdf: "PDF", md: "Markdown", csv: "CSV, for spreadsheets" };

export function ExportMenu({
  path,
  name,
  formats,
}: {
  /** Address of the export, without its format. */
  path: string;
  name: string;
  formats: (keyof typeof NAMES)[];
}) {
  const save = (format: string) =>
    download(`${path}?format=${format}`, `${name}.${format}`).catch((error: unknown) =>
      toast.error(errorMessage(error, "The file could not be created.")),
    );
  return (
    <Menu
      trigger={
        <Button>
          <Download aria-hidden className="size-4" /> Export
        </Button>
      }
    >
      {formats.map((format) => (
        <MenuItem key={format} onSelect={() => void save(format)}>
          {NAMES[format]}
        </MenuItem>
      ))}
    </Menu>
  );
}
