import { PageHeader, Tabs } from "@/components/ui/Layout";
import { Loaded } from "@/components/ui/Feedback";
import { useTitle } from "@/lib/hooks";
import { useMe } from "@/lib/queries";
import { useUrlState } from "@/lib/useUrlState";
import { AccountTab } from "./settings/AccountTab";
import { AiTab } from "./settings/AiTab";
import { PreferencesTab } from "./settings/PreferencesTab";
import { SecurityTab } from "./settings/SecurityTab";

export default function Settings() {
  useTitle("Settings");
  const [url, setUrl] = useUrlState();
  const me = useMe();
  return (
    <>
      <PageHeader title="Settings" />
      <Loaded query={me}>
        {(user) => (
          <Tabs
            value={url.tab ?? "account"}
            onChange={(tab) => setUrl({ tab: tab === "account" ? null : tab })}
            tabs={[
              { id: "account", label: "Account", content: <AccountTab user={user} /> },
              {
                id: "preferences",
                label: "Preferences",
                content: <PreferencesTab user={user} />,
              },
              { id: "ai", label: "AI model", content: <AiTab /> },
              { id: "security", label: "Security", content: <SecurityTab user={user} /> },
            ]}
          />
        )}
      </Loaded>
    </>
  );
}
