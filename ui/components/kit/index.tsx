"use client";

import { useState, type ReactNode } from "react";

// The inspector's reusable pieces, for any panel that shows a record section by
// section (the receipt first; the author asked, 20 December 2026, that UI be built so
// it can be added throughout). Nothing here knows what a receipt is: a panel maps its
// record onto these.

// A titled section of a panel. `collapsible` sections start open unless `closed`;
// an empty section shows `empty` rather than nothing, so absence is visible.
export function Section({
  title,
  children,
  empty,
  isEmpty = false,
  collapsible = false,
  closed = false,
  testId,
  count,
}: {
  title: string;
  children?: ReactNode;
  empty?: string;
  isEmpty?: boolean;
  collapsible?: boolean;
  closed?: boolean;
  testId?: string;
  count?: number;
}) {
  const [open, setOpen] = useState(!closed);
  const heading = (
    <>
      {title}
      {count !== undefined && <span className="kit-count">{count}</span>}
    </>
  );
  return (
    <section className="kit-section" data-testid={testId}>
      {collapsible ? (
        <h3>
          <button className="kit-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? "▾" : "▸"} {heading}
          </button>
        </h3>
      ) : (
        <h3>{heading}</h3>
      )}
      {(!collapsible || open) &&
        (isEmpty ? <p className="empty">{empty ?? "(none)"}</p> : children)}
    </section>
  );
}

// A small label. `tone` picks a colour family from the stylesheet (`kit-tone-<tone>`),
// so a new kind of status needs one CSS rule, not a new component.
export function Badge({
  tone = "neutral",
  title,
  children,
}: {
  tone?: string;
  title?: string;
  children: ReactNode;
}) {
  return (
    <span className={`badge kit-tone-${tone}`} title={title}>
      {children}
    </span>
  );
}

// A list of entries, each an optional badge, a main line and an optional detail.
export interface Entry {
  key: string;
  badge?: { tone: string; label: string; title?: string };
  main: ReactNode;
  detail?: ReactNode;
}

export function EntryList({ entries, testId }: { entries: Entry[]; testId?: string }) {
  return (
    <ul className="kit-entries" data-testid={testId}>
      {entries.map((e) => (
        <li key={e.key} className="kit-entry">
          {e.badge && (
            <Badge tone={e.badge.tone} title={e.badge.title}>
              {e.badge.label}
            </Badge>
          )}
          <div className="kit-entry-body">
            <div className="kit-entry-main">{e.main}</div>
            {e.detail && <div className="kit-entry-detail">{e.detail}</div>}
          </div>
        </li>
      ))}
    </ul>
  );
}

// A record's loading and error states, shown the same way everywhere.
export function Pending({ state, error }: { state: "idle" | "loading" | "error"; error?: string }) {
  if (state === "idle") return null;
  if (state === "loading") return <p className="note">Loading…</p>;
  return <p className="note kit-error">{error}</p>;
}
