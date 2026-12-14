import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter } from "react-router-dom";
import { Toaster } from "sonner";
import { App } from "./App";
import { queryClient } from "./lib/queries";
import { useTheme } from "./lib/theme";

export function Root() {
  const dark = useTheme((s) => s.dark);
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <App />
      </BrowserRouter>
      <Toaster richColors closeButton theme={dark ? "dark" : "light"} />
    </QueryClientProvider>
  );
}
