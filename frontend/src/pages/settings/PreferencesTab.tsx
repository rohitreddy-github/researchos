import { YearInput } from "@/components/YearInput";
import { Checkbox } from "@/components/ui/Form";
import { api } from "@/lib/api";
import { useAction } from "@/lib/queries";
import { useTheme } from "@/lib/theme";
import type { Preferences, User } from "@/lib/types";
import { Section } from "./Section";

const THEMES = [
  ["system", "Same as this device"],
  ["light", "Light"],
  ["dark", "Dark"],
] as const;

export function PreferencesTab({ user }: { user: User }) {
  const { theme, setTheme } = useTheme();
  const save = useAction(
    (changes: Partial<Preferences>) =>
      api.put("/users/me/preferences", { ...user.preferences, ...changes }),
    { touches: ["me"] },
  );
  return (
    <>
      <Section title="Theme">
        <fieldset className="space-y-2">
          <legend className="sr-only">Theme</legend>
          {THEMES.map(([id, name]) => (
            <label key={id} className="flex cursor-pointer items-center gap-2.5">
              <input
                type="radio"
                name="theme"
                className="size-4 accent-primary"
                checked={theme === id}
                onChange={() => {
                  setTheme(id);
                  save.mutate({ theme: id });
                }}
              />
              {name}
            </label>
          ))}
        </fieldset>
      </Section>
      <Section
        title="Search"
        description="Leave older papers out of search results unless you change the year there."
      >
        <YearInput
          label="From year"
          value={user.preferences.default_year_from?.toString()}
          set={(year) => save.mutate({ default_year_from: year ? Number(year) : null })}
        />
      </Section>
      <Section title="Answers">
        <Checkbox
          label="Show answers while they are being written"
          checked={user.preferences.stream_answers}
          onChange={(e) => save.mutate({ stream_answers: e.target.checked })}
        />
      </Section>
    </>
  );
}
