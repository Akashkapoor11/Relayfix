import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  Layers,
  Inbox,
  BookOpen,
  ChartNoAxesCombined,
  History,
  RotateCcw,
  Search,
  ArrowRight,
  Play,
  FileSpreadsheet,
  CheckCircle2,
  GitBranch,
  Download,
  ChevronRight,
  X,
  ShieldCheck,
  KeyRound,
} from "lucide-react";
import { Comparison, Trace } from "./Comparison";
import { RelayScene } from "./RelayScene";
import {
  ArrowDownToLine,
  ChevronDown,
  ChevronUp,
  Orbit,
  MapPin,
  CircleDashed,
  Sparkles,
  Boxes,
  LockKeyhole,
  Bot,
  PanelLeft,
} from "lucide-react";
import "@fontsource-variable/inter";
import "@fontsource-variable/manrope";
import "./style.css";
import { api } from "./api";
import type { Ticket, Run, State, RecordRow } from "./contracts";
const tabs = ["Inbox", "Fix library", "Performance", "Activity"];
const icons = [Inbox, BookOpen, ChartNoAxesCombined, History];
function median(values: number[]): number {
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}
function App() {
  const [s, set] = useState<State>(),
    [tab, go] = useState(0),
    [id, pick] = useState(101),
    [q, search] = useState(""),
    [filter, choose] = useState("All"),
    [busy, wait] = useState(false),
    [err, error] = useState(""),
    [dialog, show] = useState(""),
    [secret, key] = useState(""),
    [rows, results] = useState<RecordRow[]>([]);
  const [expanded, expand] = useState(false);
  useEffect(() => {
    if (!dialog) return;
    const box = document.querySelector<HTMLDialogElement>("dialog");
    box?.showModal();
    return () => box?.close();
  }, [dialog]);
  const refresh = () => api.state().then(set);
  useEffect(() => {
    refresh().catch((e) => error(e.message));
  }, []);
  if (!s)
    return (
      <main>
        {err || "Opening your workspace…"}{" "}
        {err && <button onClick={() => location.reload()}>Refresh</button>}
      </main>
    );
  const t = s.tickets.find((a) => a.id === id)!,
    r = s.runs[id],
    fix = s.bank[r?.human ? r.rule.topic : t.topic];
  const waiting = r && s.pending?.[r.rule.topic] === r.runId;
  const decisions = s.decisions ?? [];
  const reused = decisions.filter((item) => item.status === "Reused").length;
  const withheld = decisions.filter(
    (item) => item.recalled && item.status === "Escalated",
  ).length;
  const pairs = decisions.flatMap((run) => {
    if (run.status !== "Reused" || !run.rule.originRun) return [];
    const latest = s.runs[run.rule.source];
    const source =
      decisions.find((item) => item.runId === run.rule.originRun) ??
      (latest?.runId === run.rule.originRun
        ? { ...latest, ticket: run.rule.source }
        : undefined);
    return source ? [{ source, run }] : [];
  });
  const trials = s.trials ?? [];
  const trial = trials.find((x) => x.ticket === id);
  const eligible = s.bank[t.topic];
  const status = (a: Ticket) =>
    Object.values(s.bank).some((f) => f.source === a.id)
      ? "Published"
      : s.runs[a.id]?.status || "Open";
  const list = s.tickets.filter(
    (x) =>
      (filter === "All" || status(x) === filter) &&
      [x.id, x.title, x.city, x.topic]
        .join(" ")
        .toLowerCase()
        .includes(q.toLowerCase()),
  );
  const open = (n: number) => {
    pick(n);
    expand(false);
    go(0);
    error("");
  };
  async function act(op: string) {
    if (s!.live && !secret && op !== "benchmark") {
      show("access");
      return;
    }
    wait(true);
    error("");
    show("");
    try {
      if (op === "benchmark") results(await api.benchmark());
      else {
        await api.update(op, id, s!.rev, secret);
        await refresh();
        if (op === "reset") {
          open(101);
          search("");
          choose("All");
          results([]);
        }
      }
    } catch (e) {
      error((e as Error).message);
    } finally {
      wait(false);
    }
  }
  function download(data: string, name: string) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([data], { type: "text/plain" }));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 500);
  }
  const move = (i: number) => {
    go(i);
    error("");
  };
  const stage = ["Atlas", "Nova", "Lumen"].indexOf(t.agent);
  const count = Object.keys(s.runs).length;
  const stats = [
    ["Approved fixes", Object.keys(s.bank).length],
    [
      "Reused",
      Object.values(s.runs).filter((x) => x.status === "Reused").length,
    ],
    [
      "Escalated",
      Object.values(s.runs).filter((x) => x.status === "Escalated").length,
    ],
  ];
  return (
    <>
      <header>
        <div className="top">
          <strong>
            <span className="logo">
              <Layers />
            </span>
            RelayFix
          </strong>
          <nav>
            {tabs.map((text, i) => {
              const Icon = icons[i];
              return (
                <button
                  key={text}
                  disabled={busy}
                  aria-current={tab === i ? "page" : undefined}
                  className={tab === i ? "active" : ""}
                  onClick={() => move(i)}
                >
                  <Icon />
                  {text}
                </button>
              );
            })}
          </nav>
          <span className="mode">
            {s.live ? "Meko · Live mode" : "Local sandbox"}
          </span>
          <button
            aria-label={s.live ? "Reviewer access" : "Reset workspace"}
            onClick={() => show(s.live ? "access" : "reset")}
            disabled={busy}
          >
            {s.live ? <KeyRound /> : <RotateCcw />}
          </button>
        </div>
      </header>
      <main>
        <div className={"hero stage" + stage}>
          <RelayScene stage={stage} working={busy} />
          <div className="intro">
            <small>
              <Orbit /> IMPORT SUPPORT <span className="tick" />{" "}
              {s.live ? "SYNTHETIC DEMO" : "LOCAL RULES"}
            </small>
            <h1>
              {
                [
                  "Support workspace",
                  "Fix library",
                  "Performance lab",
                  "Activity log",
                ][tab]
              }
            </h1>
            <p>
              {
                [
                  "Learn a fix, reuse it, then catch a misleading match.",
                  "Review the fixes agents can use across tickets.",
                  "Compare the same 48 tickets with and without shared fixes.",
                  "Follow investigations and reviewer actions across the team.",
                ][tab]
              }
            </p>
            {tab === 0 ? (
              <div className="guide" aria-label="Guided tickets">
                {["Learn a fix", "Reuse it", "Catch a mismatch"].map((x, i) => (
                  <button
                    key={x}
                    aria-pressed={id === 101 + i}
                    disabled={busy}
                    onClick={() => {
                      open(101 + i);
                      choose("All");
                      search("");
                    }}
                    className={id === 101 + i ? "current" : ""}
                  >
                    <span>{s.runs[101 + i] ? <CheckCircle2 /> : i + 1}</span>
                    {x}
                  </button>
                ))}
              </div>
            ) : (
              <button className="secondary" onClick={() => go(0)}>
                <Inbox />
                Back to inbox
              </button>
            )}
          </div>
        </div>
        <div className="overview">
          <div className="meter">
            <span className="track">
              <span style={{ width: (count / 48) * 100 + "%" }} />
            </span>
            <b>{count} / 48 reviewed</b>
          </div>
          <div className="totals">
            {stats.map(([label, value], i) => (
              <span key={label}>
                <span className={"dot d" + i} />
                {label}
                <b>{value}</b>
              </span>
            ))}
          </div>
        </div>
        {s.liveAvailable && (
          <div className="mode-switch">
            <span>
              {s.live
                ? "Shared Meko workspace · Reviewer key required to run"
                : "Private sandbox · No external AI calls"}
            </span>
            <a href={s.live ? "/?demo=1" : "/"}>
              {s.live ? "Try the sandbox" : "View live workspace"} →
            </a>
          </div>
        )}
        {err && (
          <p role="alert">
            {err} <button onClick={() => location.reload()}>Refresh</button>
          </p>
        )}
        {tab === 0 ? (
          <>
            <div className="desk">
              <section className={"side " + (expanded ? "expand" : "")}>
                <button
                  className="browse"
                  aria-expanded={expanded}
                  onClick={() => expand(!expanded)}
                >
                  <PanelLeft />
                  Browse tickets · {list.length}
                  {expanded ? <ChevronUp /> : <ChevronDown />}
                </button>
                <div className="bar">
                  <b>
                    <Inbox />
                    Tickets <em>{list.length}</em>
                  </b>
                  <select
                    aria-label="Status"
                    value={filter}
                    onChange={(e) => choose(e.target.value)}
                  >
                    {[
                      "All",
                      "Open",
                      "Verified",
                      "Published",
                      "Reused",
                      "Escalated",
                    ].map((x) => (
                      <option key={x}>{x}</option>
                    ))}
                  </select>
                </div>
                <div className="search">
                  <Search />
                  <input
                    aria-label="Search tickets"
                    placeholder="Search tickets…"
                    value={q}
                    onChange={(e) => search(e.target.value)}
                  />
                </div>
                <div className="tickets">
                  {list.map((x) => (
                    <button
                      disabled={busy}
                      key={x.id}
                      aria-pressed={x.id === id}
                      className={x.id === id ? "selected" : ""}
                      onClick={() => open(x.id)}
                    >
                      <div className="bar">
                        <span>
                          #{x.id} <span className="tick" /> {x.city}
                        </span>
                        <i className={status(x)}>{status(x)}</i>
                      </div>
                      <b>{x.title}</b>
                    </button>
                  ))}
                  {!list.length && <p>No tickets match.</p>}
                </div>
              </section>
              <section className="work" key={id} aria-live="polite">
                <div className="bar">
                  <small>
                    <span className="number">#{id}</span>{" "}
                    <span className="tick" /> <MapPin /> {t.city}{" "}
                    <span className="tick" /> Importer {t.version}
                  </small>
                  <i className={status(t)}>{status(t)}</i>
                </div>
                <h2>{t.title}</h2>
                <p>{t.body}</p>
                <div className="file">
                  <b>
                    <FileSpreadsheet /> import-{id}.csv{" "}
                    <button
                      className="filedownload"
                      aria-label="Download sample CSV"
                      title="Download sample CSV"
                      onClick={() => download(t.raw, "import-" + id + ".csv")}
                    >
                      <ArrowDownToLine />
                    </button>
                  </b>
                  <pre>
                    {t.raw
                      .replace("\ufeff", "[BOM]")
                      .split("\n")
                      .map((line, i) => (
                        <span key={i}>
                          <em>{i + 1}</em>
                          {line}
                        </span>
                      ))}
                  </pre>
                </div>
                <div className="actions">
                  <span className="agent">
                    <span className={"avatar a" + stage}>
                      <Bot />
                    </span>
                    <span>
                      <b>{t.agent}</b>
                      <small>Assigned agent</small>
                    </span>
                  </span>
                  <button
                    disabled={busy || waiting || fix?.source === id}
                    className="primary"
                    onClick={() => act("run")}
                  >
                    <Sparkles />
                    {busy
                      ? "Working…"
                      : waiting
                        ? "Pending"
                        : fix?.source === id
                          ? "Approved"
                          : r
                            ? "Run again"
                            : "Investigate"}
                    <ArrowRight />
                  </button>
                </div>
                {r ? (
                  <>
                    <div className={"out " + (!r.output ? "fail" : "")}>
                      <b>
                        <ShieldCheck />
                        {r.output ? "Verified on a copy" : "Fix withheld"}
                      </b>
                      <h3>{r.rule.fix}</h3>
                      <p>{r.note}</p>
                      {r.output && <pre>{r.output}</pre>}
                    </div>
                    {r.status === "Escalated" && t.topic === "Column count" && (
                      <button
                        disabled={busy}
                        className="secondary"
                        onClick={() => act("resolve")}
                      >
                        Reviewer · Test quoted fields
                      </button>
                    )}
                    {r.human && (
                      <p>
                        Reviewer correction passed.{" "}
                        {fix
                          ? "An approved rule already exists."
                          : "Publish the quote-aware fix, then open #107."}
                      </p>
                    )}
                    {r.human && fix?.source === id && (
                      <button
                        className="primary"
                        disabled={busy}
                        onClick={() => open(107)}
                      >
                        Test on #107 <ArrowRight />
                      </button>
                    )}
                    {waiting && (
                      <>
                        <p>
                          Awaiting confirmation from shared knowledge. Checking
                          again will only read the index.
                        </p>
                        <button
                          disabled={busy}
                          className="primary"
                          onClick={() => act("reconcile")}
                        >
                          Check publication
                        </button>
                      </>
                    )}
                    {r.output &&
                      !fix &&
                      !waiting &&
                      r.status === "Verified" && (
                        <button
                          className="primary"
                          disabled={busy}
                          onClick={() => show("publish")}
                        >
                          Review &amp; publish <ArrowRight />
                        </button>
                      )}
                    {fix?.source === id && (
                      <button
                        className="secondary"
                        disabled={busy}
                        onClick={() => show("retire")}
                      >
                        Retire from registry
                      </button>
                    )}
                    <button
                      className="secondary"
                      onClick={() =>
                        download(
                          JSON.stringify(r, null, 2),
                          "ticket-" + id + ".json",
                        )
                      }
                    >
                      <Download />
                      Evidence
                    </button>
                  </>
                ) : (
                  <p className="hint">
                    <LockKeyhole />
                    Checks run on a copy. The original stays unchanged.
                  </p>
                )}
                {eligible && eligible.source !== id && (
                  <button
                    className="secondary"
                    disabled={busy}
                    onClick={() => (s.live ? show("compare") : act("compare"))}
                  >
                    <GitBranch /> Compare with fresh diagnosis
                  </button>
                )}
                {trial && <Comparison trial={trial} live={s.live} />}
              </section>
              <section className="proof">
                <b>
                  <Boxes />
                  Shared knowledge
                </b>
                {fix ? (
                  <div className="rule">
                    <small>
                      {fix.code} · {fix.version}
                    </small>
                    <h3>{fix.fix}</h3>
                    <button disabled={busy} onClick={() => open(fix.source)}>
                      Source #{fix.source}
                      <ChevronRight />
                    </button>
                  </div>
                ) : (
                  <div className="empty">
                    <div className="mini">
                      <Layers />
                      <Layers />
                      <Layers />
                    </div>
                    <b>No approved fix yet</b>
                    <p>
                      Verified fixes for this topic will appear here after
                      approval.
                    </p>
                  </div>
                )}
                <hr />
                <b>
                  <GitBranch /> Decision trace
                </b>
                {r ? (
                  <>
                    <ol>
                      {r.trace.map(([x, y], i) => (
                        <li key={i}>
                          <b>{x}</b>
                          <p>{y}</p>
                        </li>
                      ))}
                    </ol>
                    <small>RUN {r.runId.slice(0, 8)}</small>
                    {r.conversation && (
                      <p>
                        Conversation {r.conversation}
                        <br />
                        {r.messageId && (
                          <>
                            Meko message {r.messageId}
                            <br />
                          </>
                        )}
                        Meko trace{" "}
                        {r.remoteTrace || "unavailable (view in Meko Portal)"}
                        <br />
                        Tokens {r.usage ?? "unavailable"} · {r.elapsedMs} ms
                      </p>
                    )}
                  </>
                ) : (
                  <div className="pending">
                    <p>Awaiting investigation</p>
                    {[
                      "Search shared fixes",
                      "Verify on a copy",
                      "Record decision",
                    ].map((x) => (
                      <span key={x}>
                        <CircleDashed />
                        {x}
                      </span>
                    ))}
                  </div>
                )}
              </section>
            </div>
          </>
        ) : null}
        {tab === 1 && (
          <section>
            <h2>Approved resolutions</h2>
            <p>
              Only active approvals can be reused. Retirement blocks future
              reuse in this workspace.
            </p>
            {Object.values(s.bank).map((x) => (
              <button
                key={x.code}
                className="line"
                onClick={() => open(x.source)}
              >
                <div>
                  {x.code} · {x.fix}
                  <p>
                    Last 100 decisions ·{" "}
                    {
                      decisions.filter(
                        (d) =>
                          d.rule.originRun === x.originRun &&
                          d.recalled &&
                          d.status === "Reused",
                      ).length
                    }{" "}
                    successful reuses ·{" "}
                    {
                      decisions.filter(
                        (d) =>
                          d.rule.originRun === x.originRun &&
                          d.recalled &&
                          d.status === "Escalated",
                      ).length
                    }{" "}
                    withheld
                  </p>
                </div>
                <span>
                  #{x.source} <ArrowRight />
                </span>
              </button>
            ))}
            {!Object.keys(s.bank).length && (
              <button className="primary" onClick={() => open(101)}>
                Start with ticket #101 <ArrowRight />
              </button>
            )}
          </section>
        )}
        {tab === 2 && (
          <section>
            {trials.length > 0 && (
              <>
                <h2>Same-ticket comparisons</h2>
                <p>
                  Latest {trials.length} completed pairs · Both runs use the
                  same input. Steps count trace entries. Matching outputs
                  establish agreement only.
                </p>
                <button
                  className="secondary"
                  onClick={() =>
                    download(
                      JSON.stringify(
                        { mode: s.live ? "live" : "sandbox", trials },
                        null,
                        2,
                      ),
                      "comparisons.json",
                    )
                  }
                >
                  <Download /> Export comparisons
                </button>
                {(() => {
                  const tokPairs = trials.filter(
                    (x) => x.fresh.usage != null && x.shared.usage != null,
                  );
                  const msPairs = trials.filter((x) =>
                    s.live
                      ? x.fresh.elapsedMs != null && x.shared.elapsedMs != null
                      : x.fresh.us != null && x.shared.us != null,
                  );
                  const freshTok = tokPairs.length
                    ? median(tokPairs.map((x) => x.fresh.usage!))
                    : null;
                  const sharedTok = tokPairs.length
                    ? median(tokPairs.map((x) => x.shared.usage!))
                    : null;
                  const tokDrop =
                    freshTok && sharedTok != null
                      ? (((freshTok - sharedTok) / freshTok) * 100).toFixed(1)
                      : null;
                  const freshTime = msPairs.length
                    ? median(
                        msPairs.map((x) =>
                          s.live ? x.fresh.elapsedMs! : x.fresh.us!,
                        ),
                      )
                    : null;
                  const sharedTime = msPairs.length
                    ? median(
                        msPairs.map((x) =>
                          s.live ? x.shared.elapsedMs! : x.shared.us!,
                        ),
                      )
                    : null;
                  const timeDrop =
                    freshTime && sharedTime != null
                      ? (((freshTime - sharedTime) / freshTime) * 100).toFixed(
                          1,
                        )
                      : null;
                  const misses = trials.filter(
                    (x) => !x.shared.recalled,
                  ).length;
                  const disagreements = trials.filter(
                    (x) => x.fresh.output !== x.shared.output,
                  ).length;
                  return (
                    <div className="cards">
                      <div className="rule">
                        <b>Median tokens ({tokPairs.length} pairs)</b>
                        <h2>
                          {tokDrop != null
                            ? `-${tokDrop}%`
                            : s.live
                              ? "Unavailable"
                              : "Sandbox"}
                        </h2>
                        <p>
                          {freshTok != null && sharedTok != null
                            ? `${Math.round(freshTok)} → ${Math.round(sharedTok)} tokens`
                            : "No model token counts in sandbox"}
                        </p>
                      </div>
                      <div className="rule">
                        <b>Median latency ({msPairs.length} pairs)</b>
                        <h2>{timeDrop != null ? `-${timeDrop}%` : "—"}</h2>
                        <p>
                          {freshTime != null && sharedTime != null
                            ? s.live
                              ? `${(freshTime / 1000).toFixed(2)}s → ${(sharedTime / 1000).toFixed(2)}s`
                              : `${freshTime.toFixed(1)} µs → ${sharedTime.toFixed(1)} µs`
                            : "Timing unavailable"}
                        </p>
                      </div>
                      <div className="rule">
                        <b>Recall &amp; agreement ({trials.length} pairs)</b>
                        <h2>{disagreements === 0 ? "100%" : "Check"}</h2>
                        <p>
                          {misses} recall misses · {disagreements} disagreements
                        </p>
                      </div>
                    </div>
                  );
                })()}
                <Comparison trial={trials[0]} live={s.live} />
                {trials.slice(1).map((x) => (
                  <details className="archive" key={x.fresh.runId}>
                    <summary>
                      #{x.ticket} · {new Date(x.at * 1000).toLocaleString()}
                    </summary>
                    <Comparison trial={x} live={s.live} />
                  </details>
                ))}
                <hr />
              </>
            )}
            <h2>First resolution vs. repeat</h2>
            <p>
              {s.live
                ? "Server time includes retrieval, model calls, verification and conversation save. Tokens cover model calls only."
                : "Sandbox time measures local verification and decision construction. No model tokens are consumed."}{" "}
              Steps count trace entries. Reviewer wait time is excluded. Only
              linked successful repeats with a retained source appear here.
            </p>
            <p>
              Decisions reviewed {decisions.length} · Successful reuses {reused}{" "}
              · Recalled fixes withheld {withheld} · Missing sources{" "}
              {reused - pairs.length}
            </p>
            {!pairs.length ? (
              <button className="secondary" onClick={() => open(101)}>
                Start with #101 and reuse its fix on #102 <ArrowRight />
              </button>
            ) : (
              <>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        {[
                          "Fix",
                          "Source → repeat",
                          "Time (ms)",
                          "Model tokens",
                          "Steps",
                          "Agent",
                        ].map((h) => (
                          <th key={h}>{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {pairs.map(({ source: a, run: b }) => {
                        const ms = (v: Run) =>
                          s.live
                            ? (v.elapsedMs ?? "—")
                            : v.us == null
                              ? "—"
                              : (v.us / 1000).toFixed(4);
                        return (
                          <tr key={b.runId}>
                            <td>{b.rule.code}</td>
                            <td>
                              <button onClick={() => open(b.ticket)}>
                                #{a.ticket} → #{b.ticket}
                              </button>
                            </td>
                            <td>
                              {ms(a)} → {ms(b)}
                            </td>
                            <td>
                              {a.usage ?? "—"} → {b.usage ?? "—"}
                            </td>
                            <td>
                              {a.trace.length} → {b.trace.length}
                            </td>
                            <td>
                              {a.human
                                ? "Reviewer"
                                : s.tickets.find((v) => v.id === a.ticket)
                                    ?.agent}{" "}
                              →{" "}
                              {s.tickets.find((v) => v.id === b.ticket)?.agent}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
                <button
                  className="secondary"
                  onClick={() =>
                    download(
                      JSON.stringify(
                        {
                          mode: s.live ? "live" : "sandbox",
                          pairs,
                          withheld,
                          missingSources: reused - pairs.length,
                          decisionCount: decisions.length,
                        },
                        null,
                        2,
                      ),
                      "resolution-pairs.json",
                    )
                  }
                >
                  <Download />
                  Export pairs
                </button>
              </>
            )}
            <hr />
            <h2>Local policy benchmark</h2>
            <p>
              48 fixed tickets per arm. Shared mode simulates approval after
              each first passing check. Steps count programmed workflow stages.
              Timings measure local rule execution only. This test measures
              neither Meko nor model performance. Tokens are unavailable.
            </p>
            <button
              className="primary"
              disabled={busy}
              onClick={() => act("benchmark")}
            >
              Run 96 checks <Play />
            </button>
            {rows.length > 0 && (
              <>
                <button
                  className="secondary"
                  onClick={() =>
                    download(
                      [
                        Object.keys(rows[0]).join(","),
                        ...rows.map((x) => Object.values(x).join(",")),
                      ].join("\n"),
                      "benchmark.csv",
                    )
                  }
                >
                  <Download />
                  CSV
                </button>
                <div className="cards">
                  {["Isolated", "Shared"].map((x) => {
                    const group = rows.filter((y) => y.arm === x);
                    return (
                      <div className="rule" key={x}>
                        <b>{x}</b>
                        <h2>{group.reduce((a, y) => a + y.steps, 0)} steps</h2>
                        <span className="track">
                          <span
                            style={{
                              width:
                                (100 * group.reduce((a, y) => a + y.steps, 0)) /
                                  Math.max(
                                    1,
                                    ...["Shared", "Isolated"].map((name) =>
                                      rows
                                        .filter((z) => z.arm === name)
                                        .reduce((a, y) => a + y.steps, 0),
                                    ),
                                  ) +
                                "%",
                            }}
                          />
                        </span>
                        <p>
                          {group.filter((y) => y.outcome === "Reused").length}{" "}
                          reused ·{" "}
                          {
                            group.filter((y) => y.outcome === "Escalated")
                              .length
                          }{" "}
                          escalated
                        </p>
                      </div>
                    );
                  })}
                </div>
                <div className="scroll">
                  <table>
                    <thead>
                      <tr>
                        {["Ticket", "Arm", "Outcome", "Steps", "Time (µs)"].map(
                          (x) => (
                            <th key={x}>{x}</th>
                          ),
                        )}
                      </tr>
                    </thead>
                    <tbody>
                      {rows.map((x) => (
                        <tr key={x.ticket + x.arm}>
                          <td>#{x.ticket}</td>
                          <td>{x.arm}</td>
                          <td>{x.outcome}</td>
                          <td>{x.steps}</td>
                          <td>{x.microseconds}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
          </section>
        )}
        {tab === 3 && (
          <section>
            {decisions.length > 0 && (
              <>
                <h2>Decision replay</h2>
                <p>
                  Open a saved investigation to inspect its original steps, even
                  after a correction. No new AI calls are made.
                </p>
                <div className="scroll">
                  {decisions.map((x) => (
                    <details key={x.runId} className="archive">
                      <summary>
                        #{x.ticket} · {x.status} ·{" "}
                        {x.human ? "Reviewer" : x.rule.code} ·{" "}
                        {x.runId.slice(0, 8)}
                      </summary>
                      <Trace run={x} />
                      <pre>{x.output ?? x.note}</pre>
                    </details>
                  ))}
                </div>
              </>
            )}
            <h2>Latest 100 actions</h2>
            {decisions.length > 0 && (
              <button
                className="secondary"
                onClick={() =>
                  download(
                    JSON.stringify(s.decisions, null, 2),
                    "decisions.json",
                  )
                }
              >
                <Download />
                Export decisions
              </button>
            )}
            {!s.history.length && <p>No actions yet.</p>}
            {s.history.map((x, i) => (
              <button className="line" key={i} onClick={() => open(x.ticket)}>
                #{x.ticket} · {x.agent} · {x.action}
                <span>{new Date(x.at * 1000).toLocaleString()}</span>
              </button>
            ))}
          </section>
        )}
      </main>
      {dialog && (
        <dialog aria-label="Review action" onCancel={() => show("")}>
          <section>
            <div className="bar">
              <h2>
                {
                  {
                    access: "Reviewer access",
                    compare: "Run a live comparison?",
                    publish: "Publish this fix?",
                    reset: "Reset sandbox?",
                    retire: "Retire this fix?",
                  }[dialog]
                }
              </h2>
              <button aria-label="Cancel" onClick={() => show("")}>
                <X />
              </button>
            </div>
            {dialog === "access" ? (
              <>
                <p>
                  Enter your reviewer key to enable live actions. For a private
                  demo, <a href="/?demo=1">open the sandbox</a>.
                </p>
                <input
                  type="password"
                  aria-label="Reviewer key"
                  placeholder="Reviewer key"
                  value={secret}
                  onChange={(e) => key(e.target.value)}
                />
              </>
            ) : dialog === "compare" ? (
              <p>
                Run two investigations on #{id}. Both search Meko and save
                conversations. The control ignores recall. This can bill up to
                four model calls. No fix is published.
              </p>
            ) : dialog === "publish" ? (
              <>
                <pre>{r.preview}</pre>
                <p>
                  {s.live
                    ? "Meko promotion is one-way. It removes this private memory and shares it with all datapack members."
                    : "Share this verified rule inside your local sandbox."}
                </p>
              </>
            ) : (
              <p>
                {dialog === "reset"
                  ? "Clear local approvals, activity and results for this browser."
                  : "Block reuse here. This does not remove remote knowledge."}
              </p>
            )}
            <button
              className="primary"
              onClick={() => (dialog === "access" ? show("") : act(dialog))}
            >
              {dialog === "access" ? "Done" : "Confirm " + dialog}
              <CheckCircle2 />
            </button>
          </section>
        </dialog>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
