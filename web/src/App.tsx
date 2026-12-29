// The frame around every page: navigation, light or dark mode, loading and errors.

import { AppShell } from "@astryxdesign/core/AppShell";
import { Theme } from "@astryxdesign/core/theme";
import { lazy, Suspense, useDeferredValue, useMemo, useState } from "react";

import { usePagePosition } from "./backButton.ts";
import { ErrorBoundary } from "./components/ErrorBoundary.tsx";
import { Navigation } from "./components/Navigation.tsx";
import { PageError } from "./components/PageError.tsx";
import { PageLoading } from "./components/PageLoading.tsx";
import type { MonthlyRate } from "./data.ts";
import { DEFAULTS, type Settings } from "./lib/affordability.ts";
import { NotFoundPage } from "./pages/NotFoundPage.tsx";
import { type Route, useRoute } from "./router.ts";
import { SettingsContext } from "./settings.ts";
import { housingTheme } from "./theme/housing.js";
import { useColorMode } from "./useColorMode.ts";

// The browser downloads the code of a page when a reader opens it.
const OverviewPage = lazy(() => import("./pages/OverviewPage.tsx"));
const MetroPage = lazy(() => import("./pages/MetroPage.tsx"));
const MethodPage = lazy(() => import("./pages/MethodPage.tsx"));

function Page({ route }: { route: Route }) {
  switch (route.page) {
    case "overview":
      return <OverviewPage />;
    case "metro":
      return <MetroPage code={route.code} />;
    case "method":
      return <MethodPage section={route.section} />;
    case "not-found":
      return <NotFoundPage />;
  }
}

export function App({ latestRate }: { latestRate: MonthlyRate | null }) {
  const route = useRoute();
  const shown = useDeferredValue(route); // the old page stays on the screen until the new one has its data
  const [mode, setMode] = useColorMode();
  const [settings, setSettings] = useState<Settings>({ ...DEFAULTS, rate: latestRate?.rate ?? DEFAULTS.rate });
  const shared = useMemo(
    () => ({ settings, change: (next: Partial<Settings>) => setSettings((now) => ({ ...now, ...next })), latestRate }),
    [settings, latestRate],
  );
  usePagePosition(shown);
  return (
    <Theme theme={housingTheme} mode={mode}>
      <SettingsContext value={shared}>
        <AppShell height="auto" mobileNav={{ breakpoint: "md" }} topNav={<Navigation route={route} onModeChange={setMode} />}>
          <Suspense fallback={<PageLoading />}>
            <ErrorBoundary key={JSON.stringify(shown)} fallback={<PageError />}>
              <Page route={shown} />
            </ErrorBoundary>
          </Suspense>
        </AppShell>
      </SettingsContext>
    </Theme>
  );
}
