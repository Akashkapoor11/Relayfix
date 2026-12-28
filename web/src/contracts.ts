import { z } from "zod";
const count = z.number().int().nonnegative();
const text = z.string();
const ticket = z.object({
  id: count,
  topic: text,
  title: text,
  body: text,
  raw: text,
  city: text,
  version: text,
  agent: z.enum(["Atlas", "Nova", "Lumen"]),
});
const rule = z.looseObject({
  code: text,
  originRun: text.optional(),
  human: z.boolean().optional(),
  topic: text,
  fix: text,
  source: count,
  version: text,
});
const outcome = z.enum(["Verified", "Escalated", "Reused"]);
const run = z.looseObject({
  rule,
  output: text.nullable(),
  note: text,
  status: outcome,
  trace: z.array(z.tuple([text, text])),
  recalled: z.boolean(),
  retired: z.boolean().optional(),
  proposedFix: text.nullish(),
  testedFix: text.nullish(),
  preview: text,
  runId: text,
  conversation: text.optional(),
  remoteTrace: text.nullish(),
  messageId: text.nullish(),
  usageTracked: z.boolean().optional(),
  provider: text.optional(),
  usage: count.nullish(),
  elapsedMs: z.number().nonnegative().optional(),
  us: z.number().nonnegative().optional(),
  human: z.boolean().optional(),
  model: text.optional(),
  modelCalls: count.optional(),
});
export const revision = z.object({ rev: count });
export const workspace = revision
  .extend({
    decisions: z.array(run.extend({ ticket: count })).optional(),
    tickets: z.array(ticket).nonempty(),
    runs: z.record(text, run),
    bank: z.record(text, rule),
    trials: z
      .array(
        z.object({
          ticket: count,
          at: count,
          originRun: text,
          fresh: run,
          shared: run,
        }),
      )
      .optional(),
    failedComparisons: z
      .array(
        z.object({
          ticket: count,
          at: count,
          originRun: text,
          requestId: text,
        }),
      )
      .optional(),
    pending: z.record(text, text).optional(),
    live: z.boolean(),
    liveAvailable: z.boolean(),
    history: z.array(
      z.object({ at: count, ticket: count, agent: text, action: text }),
    ),
  })
  .refine(
    (value) => value.tickets.some((t) => t.id === 101),
    "Missing starter ticket",
  );
export const measurements = z.array(
  z.object({
    ticket: count,
    arm: z.enum(["Shared", "Isolated"]),
    outcome,
    steps: count,
    microseconds: z.number().nonnegative(),
    tokens: count.nullable(),
  }),
);
export type State = z.infer<typeof workspace>;
export type Run = z.infer<typeof run>;
export type Ticket = z.infer<typeof ticket>;
export type RecordRow = z.infer<typeof measurements>[number];
