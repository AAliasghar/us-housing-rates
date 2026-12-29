// Which page an address shows. The page is the part after "#", so the site works on a server that knows only files.

import { useEffect, useState } from "react";

export type Route =
  | { page: "overview" }
  | { page: "metro"; code: string }
  | { page: "method"; section?: string }
  | { page: "not-found" };

export function parseRoute(hash: string): Route {
  const path = hash.replace(/^#/, "");
  // "#limits" without a slash is a heading, and only the method page has a table of contents.
  if (path && !path.startsWith("/")) return { page: "method", section: path };
  const [page, id] = path.slice(1).split("/");
  if (!page) return { page: "overview" };
  if (page === "m" && id) return { page: "metro", code: id };
  if (page === "method") return { page: "method" };
  return { page: "not-found" };
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(location.hash));
  useEffect(() => {
    const update = () => setRoute(parseRoute(location.hash));
    addEventListener("hashchange", update);
    return () => removeEventListener("hashchange", update);
  }, []);
  return route;
}
