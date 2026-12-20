"use client";

import { useEffect, useState } from "react";

// One GET of a JSON resource, with its loading and error states: the hook any panel
// that shows a server-side record uses (the receipt first). `url` null fetches
// nothing. A 404 is an answer, carried as `error` with the API's own message, not a
// thrown failure: the inspector shows it rather than breaking.

export type Resource<T> =
  | { state: "idle" }
  | { state: "loading" }
  | { state: "error"; error: string }
  | { state: "ready"; data: T };

export function useJson<T>(url: string | null): Resource<T> {
  const [res, setRes] = useState<Resource<T>>({ state: url ? "loading" : "idle" });
  useEffect(() => {
    if (!url) {
      setRes({ state: "idle" });
      return;
    }
    let live = true;
    setRes({ state: "loading" });
    fetch(url)
      .then(async (resp) => {
        const payload = await resp.json().catch(() => ({}));
        if (!live) return;
        if (!resp.ok) setRes({ state: "error", error: payload.error ?? `${url}: ${resp.status}` });
        else setRes({ state: "ready", data: payload as T });
      })
      .catch((e: unknown) => live && setRes({ state: "error", error: String(e) }));
    return () => {
      live = false;
    };
  }, [url]);
  return res;
}
