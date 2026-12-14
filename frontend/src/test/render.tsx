import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter, useLocation } from "react-router-dom";
import { Toaster } from "sonner";
import { queryClient } from "@/lib/queries";

function Address() {
  const { pathname, search } = useLocation();
  return <p data-testid="address">{pathname + search}</p>;
}

/** Renders a page as the app does, with its current address readable by the test. */
export function renderApp(ui: ReactNode, address = "/") {
  const client = new QueryClient({
    defaultOptions: {
      queries: { ...queryClient.getDefaultOptions().queries, retry: false },
    },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[address]}>
        {ui}
        <Address />
      </MemoryRouter>
      <Toaster />
    </QueryClientProvider>,
  );
}
