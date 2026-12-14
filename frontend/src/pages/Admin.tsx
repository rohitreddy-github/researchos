import { useState } from "react";
import { Navigate } from "react-router-dom";
import { RankList } from "@/components/charts/RankList";
import { Button } from "@/components/ui/Button";
import { ConfirmButton } from "@/components/ui/Dialog";
import { Loaded, Skeleton, SkeletonList } from "@/components/ui/Feedback";
import { Input, Select } from "@/components/ui/Form";
import { Badge, Card, PageHeader, Pagination, Tabs } from "@/components/ui/Layout";
import { api } from "@/lib/api";
import {
  formatBytes,
  formatDate,
  formatDuration,
  formatNumber,
  plural,
} from "@/lib/format";
import { useDebounced, useTitle } from "@/lib/hooks";
import { useAction, useApi, useMe } from "@/lib/queries";
import type { AdminMetrics, AdminUser, Page } from "@/lib/types";
import { useUrlState } from "@/lib/useUrlState";

const PAGE_SIZE = 25;

export default function Admin() {
  useTitle("Admin");
  const me = useMe();
  const [url, setUrl] = useUrlState();
  return (
    <Loaded query={me}>
      {(user) =>
        user.role !== "admin" ? (
          <Navigate to="/dashboard" replace />
        ) : (
          <>
            <PageHeader
              title="Admin"
              description="The state of this server and its users."
            />
            <Tabs
              value={url.tab ?? "system"}
              onChange={(tab) => setUrl({ tab: tab === "system" ? null : tab })}
              tabs={[
                { id: "system", label: "System", content: <System /> },
                { id: "users", label: "Users", content: <Users myId={user.id} /> },
              ]}
            />
          </>
        )
      }
    </Loaded>
  );
}

function System() {
  const metrics = useApi<AdminMetrics>(["admin", "metrics"], "/admin/metrics", {
    refetchInterval: () => 15_000,
  });
  return (
    <Loaded query={metrics} skeleton={<Skeleton className="h-96" />}>
      {(data) => (
        <div className="space-y-4">
          <dl className="grid grid-cols-2 gap-x-6 gap-y-5 rounded-xl bg-card p-5 lg:grid-cols-4">
            <Stat
              label="Users"
              value={formatNumber(data.users.total)}
              note={`${formatNumber(data.users.new_7_days)} new in 7 days`}
            />
            <Stat
              label="Papers"
              value={formatNumber(data.papers.total)}
              note={`${formatNumber(data.papers.new_24_hours)} new in 24 hours`}
            />
            <Stat
              label="Storage"
              value={formatBytes(data.storage.bytes)}
              note={plural(data.storage.files, "file")}
            />
            <Stat
              label="Waiting jobs"
              value={
                data.queue_length === null ? "Unknown" : formatNumber(data.queue_length)
              }
              note={`${formatDuration(data.jobs.avg_duration_seconds)} per paper on average`}
            />
          </dl>
          <div className="grid gap-4 lg:grid-cols-3">
            <Card title="Services">
              <ul className="divide-y text-sm">
                {Object.entries(data.health).map(([name, state]) => (
                  <li key={name} className="flex items-center justify-between gap-3 py-2">
                    <span className="capitalize">{name.replaceAll("_", " ")}</span>
                    <Badge tone={state === "ok" ? "success" : "danger"}>
                      {state === "ok" ? "Running" : state}
                    </Badge>
                  </li>
                ))}
              </ul>
            </Card>
            <Card title="Processing jobs">
              <RankList
                empty="No jobs yet."
                rows={Object.entries(data.jobs.by_status).map(([name, value]) => ({
                  name: name[0].toUpperCase() + name.slice(1),
                  value,
                }))}
              />
            </Card>
            <Card title="AI model, last 7 days">
              <AiUse ai={data.ai} />
            </Card>
          </div>
          <Card title="Recent errors">
            <Errors errors={data.errors} />
          </Card>
        </div>
      )}
    </Loaded>
  );
}

function Stat({ label, value, note }: { label: string; value: string; note: string }) {
  return (
    <div>
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="text-2xl font-semibold tracking-tight">{value}</dd>
      <dd className="text-[13px] text-muted">{note}</dd>
    </div>
  );
}

function AiUse({ ai }: { ai: AdminMetrics["ai"] }) {
  if (!ai.last_7_days.length) {
    return (
      <p className="text-sm text-muted">
        {ai.provider === "none"
          ? "No AI model is set up."
          : `No requests to ${ai.provider}.`}
      </p>
    );
  }
  return (
    <ul className="divide-y text-sm">
      {ai.last_7_days.map((row) => (
        <li key={`${row.provider}-${row.model}`} className="py-2">
          <p className="font-medium">{row.model}</p>
          <p className="text-muted">
            {plural(row.requests, "request")}, {(row.avg_latency_ms / 1000).toFixed(1)} s on
            average{row.failures > 0 && `, ${formatNumber(row.failures)} failed`}
          </p>
        </li>
      ))}
    </ul>
  );
}

function Errors({ errors }: { errors: AdminMetrics["errors"] }) {
  if (!errors.length) return <p className="text-sm text-muted">No errors were recorded.</p>;
  return (
    <ul className="divide-y text-sm">
      {errors.map((item, i) => (
        <li key={i} className="py-2.5">
          <p className="[overflow-wrap:anywhere]">{item.error}</p>
          <p className="mt-0.5 flex flex-wrap gap-x-4 text-[13px] text-muted">
            {item.time && <span>{new Date(item.time).toLocaleString("en")}</span>}
            <span>{item.source}</span>
            {item.request_id && <span className="font-mono">{item.request_id}</span>}
          </p>
        </li>
      ))}
    </ul>
  );
}

function Users({ myId }: { myId: string }) {
  const [text, setText] = useState("");
  const [offset, setOffset] = useState(0);
  const q = useDebounced(text.trim());
  const users = useApi<Page<AdminUser>>(["admin", "users"], "/admin/users", {
    params: { q: q || undefined, skip: offset, limit: PAGE_SIZE },
    keepPrevious: true,
  });
  const update = useAction(
    ({ id, ...changes }: { id: string; is_active?: boolean; role?: string }) =>
      api.patch(`/admin/users/${id}`, changes),
    { touches: ["admin"], success: "User updated" },
  );
  return (
    <>
      <Input
        type="search"
        aria-label="Find users by name or email"
        placeholder="Find by name or email"
        className="mb-3 max-w-sm"
        value={text}
        onChange={(e) => {
          setText(e.target.value);
          setOffset(0);
        }}
      />
      <Loaded query={users} skeleton={<SkeletonList rows={5} className="h-14" />}>
        {({ items, total }) => (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead className="text-left text-muted">
                  <tr className="border-b">
                    {["User", "Joined", "Papers", "Role", "Access"].map((name) => (
                      <th key={name} scope="col" className="py-2 pr-4 font-medium">
                        {name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y">
                  {items.map((user) => (
                    <tr key={user.id}>
                      <th scope="row" className="py-2.5 pr-4 text-left font-medium">
                        {user.full_name ?? user.email}
                        {user.full_name && (
                          <span className="block font-normal text-muted">{user.email}</span>
                        )}
                      </th>
                      <td className="whitespace-nowrap py-2.5 pr-4">
                        {formatDate(user.created_at)}
                      </td>
                      <td className="py-2.5 pr-4 tabular-nums">
                        {formatNumber(user.paper_count)}
                      </td>
                      <td className="py-2.5 pr-4">
                        <Select
                          aria-label={`Role of ${user.email}`}
                          className="h-8 text-[13px]"
                          disabled={user.id === myId || update.isPending}
                          value={user.role}
                          onChange={(e) =>
                            update.mutate({ id: user.id, role: e.target.value })
                          }
                        >
                          <option value="user">User</option>
                          <option value="admin">Admin</option>
                        </Select>
                      </td>
                      <td className="py-2.5">
                        {user.id === myId ? (
                          <span className="text-muted">You</span>
                        ) : user.is_active ? (
                          <ConfirmButton
                            title={`Block ${user.email}?`}
                            description="They are signed out and cannot sign in. Their papers are kept."
                            action="Block user"
                            onConfirm={() =>
                              update.mutate({ id: user.id, is_active: false })
                            }
                            trigger={(open) => (
                              <Button size="sm" onClick={open}>
                                Block
                              </Button>
                            )}
                          />
                        ) : (
                          <Button
                            size="sm"
                            onClick={() => update.mutate({ id: user.id, is_active: true })}
                          >
                            Unblock
                          </Button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {items.length === 0 && <p className="py-6 text-muted">No users match.</p>}
            <Pagination
              offset={offset}
              limit={PAGE_SIZE}
              total={total}
              onChange={setOffset}
            />
          </>
        )}
      </Loaded>
    </>
  );
}
