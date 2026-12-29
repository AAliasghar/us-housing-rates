import { useAppShellMobile } from "@astryxdesign/core/AppShell";
import { Typeahead } from "@astryxdesign/core/Typeahead";
import { Suspense, use, useMemo } from "react";

import { loadMetros } from "../data.ts";
import { formatMetro } from "../lib/format.ts";
import { findPlaces } from "../lib/places.ts";
import { ErrorBoundary } from "./ErrorBoundary.tsx";

const MOST = 50; // more names than anyone reads

function SearchBox() {
  const { metros } = use(loadMetros());
  const { isMobile, closeMobileNav } = useAppShellMobile();
  const searchSource = useMemo(() => {
    const search = (typed: string) =>
      findPlaces(metros, typed)
        .slice(0, MOST)
        .map(({ code, name }) => ({ id: code, label: formatMetro(name) }));
    return { search, bootstrap: () => search("") };
  }, [metros]);
  return (
    <Typeahead
      label="Find a metro area"
      isLabelHidden
      placeholder="Find a metro area"
      startIcon="search"
      searchSource={searchSource}
      debounceMs={0}
      value={null}
      onChange={(item) => {
        if (!item) return;
        location.hash = `#/m/${item.id}`;
        closeMobileNav();
      }}
      emptySearchText="No metro area with this name"
      width={isMobile ? "100%" : 260}
    />
  );
}

/** A search by name that opens the page of a metro area. */
export function MetroSearch() {
  return (
    <ErrorBoundary fallback={null}>
      <Suspense>
        <SearchBox />
      </Suspense>
    </ErrorBoundary>
  );
}
