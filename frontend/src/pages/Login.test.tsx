import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it } from "vitest";
import { useAuth } from "@/lib/auth";
import { renderApp } from "@/test/render";
import { serve } from "@/test/server";
import Login from "./Login";

const providers = () => ({ data: { google_client_id: null } });

beforeEach(() => useAuth.getState().signOut());

it("explains what is missing before anything is sent", async () => {
  const calls = serve({ "GET /auth/providers": providers });
  renderApp(<Login />);
  await userEvent.type(screen.getByLabelText("Email"), "ada");
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByText(/Enter an email address/)).toBeVisible();
  expect(screen.getByText("Enter your password")).toBeVisible();
  expect(screen.getByLabelText("Email")).toBeInvalid();
  expect(calls.some((c) => c.path === "/auth/login")).toBe(false);
});

it("shows why signing in failed, then signs in", async () => {
  let attempts = 0;
  const calls = serve({
    "GET /auth/providers": providers,
    "POST /auth/login": () =>
      (attempts += 1) === 1
        ? { status: 401, data: { detail: "Incorrect email or password" } }
        : { data: { access_token: "a", refresh_token: "r" } },
  });
  renderApp(<Login />);
  await userEvent.type(screen.getByLabelText("Email"), "ada@example.com");
  await userEvent.type(screen.getByLabelText("Password"), "secret-password");
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password");

  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
  expect(await screen.findByText("/dashboard")).toBeVisible();
  expect(useAuth.getState().refreshToken).toBe("r");
  expect(String(calls.at(-1)?.body)).toContain("username=ada%40example.com");
});
