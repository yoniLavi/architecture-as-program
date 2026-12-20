"use client";

import { EntryList, Pending, Section, type Entry } from "@/components/kit";
import { receiptUrl } from "@/lib/api";
import type { Held, Receipt } from "@/lib/types";
import { useJson } from "@/lib/useJson";

// A node's receipt (weave 5.1): what is guaranteed of it and how (proved, checked,
// enforced, not held), what is trusted, what is assumed, its known holes, and how it
// was tested. Everything shown is the API's record, rendered as given; each entry's
// label is `poc/receipts.py`'s own, never a UI wording.
//
// Marked `data-since-paper2`: built after Paper 2, whose pinned inspector figures the
// e2e suite takes with such elements hidden, so a receipt never moves a figure.

const TONE: Record<Held["how"], string> = {
  proved: "proved",
  checked: "checked",
  enforced: "enforced",
  unheld: "unheld",
};

function heldEntries(held: Held[]): Entry[] {
  return held.map((h, i) => ({
    key: `${i}:${h.kind}:${h.subject}`,
    badge: { tone: TONE[h.how], label: h.how === "unheld" ? "not held" : h.how, title: h.label },
    main: (
      <>
        <span className="receipt-kind">{h.kind}</span> <code>{h.subject}</code>
      </>
    ),
    detail: h.detail || h.by,
  }));
}

const lines = (xs: string[], prefix: string): Entry[] =>
  xs.map((x, i) => ({ key: `${prefix}${i}`, main: x }));

export default function ReceiptView({ file, node }: { file: string; node: string }) {
  const res = useJson<Receipt>(receiptUrl(file, node));
  return (
    <div className="receipt" data-testid="receipt" data-since-paper2>
      <Section title="Receipt" testId="receipt-summary">
        {res.state === "ready" ? (
          <>
            <p className="receipt-summary">{res.data.summary}</p>
            {res.data.proof && (
              <p className="note">
                <code>{res.data.proof.theorem}</code> proves{" "}
                <code>{res.data.proof.statement}</code> ({res.data.proof.correctness})
              </p>
            )}
          </>
        ) : (
          <Pending state={res.state} error={res.state === "error" ? res.error : undefined} />
        )}
      </Section>
      {res.state === "ready" && (
        <>
          <Section
            title="Guaranteed"
            testId="receipt-guaranteed"
            count={res.data.guaranteed.length}
            isEmpty={res.data.guaranteed.length === 0}
            collapsible
          >
            <EntryList entries={heldEntries(res.data.guaranteed)} />
          </Section>
          <Section
            title="Assumed"
            testId="receipt-assumed"
            isEmpty={res.data.assumed.length === 0}
            collapsible
            closed
          >
            <EntryList entries={lines(res.data.assumed, "a")} />
          </Section>
          <Section
            title="Known holes"
            testId="receipt-holes"
            isEmpty={res.data.holes.length === 0}
            collapsible
            closed
          >
            <EntryList entries={lines(res.data.holes, "h")} />
          </Section>
          <Section
            title="Trusted"
            testId="receipt-trusted"
            isEmpty={res.data.trusted.length === 0}
            collapsible
            closed
          >
            <EntryList entries={lines(res.data.trusted, "t")} />
          </Section>
          <Section title="How it was tested" testId="receipt-tested" collapsible closed>
            <EntryList
              entries={Object.entries(res.data.tested).map(([k, v]) => ({
                key: k,
                main: (
                  <>
                    <b>{k}</b>: {v}
                  </>
                ),
              }))}
            />
          </Section>
        </>
      )}
    </div>
  );
}
