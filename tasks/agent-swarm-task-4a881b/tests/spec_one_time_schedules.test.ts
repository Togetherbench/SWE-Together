/**
 * Specification-derived tests for one-time schedules.
 *
 * Source of truth: the plan "One-Time Scheduled Tasks" (thoughts/taras/plans/2026-03-06-one-time-scheduled-tasks.md,
 * phases 1-4 and the Design Decisions section). Expected behaviour is written from that text, not from the
 * reference implementation. Tests named "[feature]" are expected to fail on the base commit; tests named
 * "[control]" describe existing recurring behaviour that must keep passing.
 *
 * Run by the verifier with paths to the repository under test (/workspace/agent-swarm).
 */
import { afterAll, beforeAll, describe, expect, test } from "bun:test";
import { unlink } from "node:fs/promises";
import type { IncomingMessage, ServerResponse } from "node:http";
import { EventEmitter } from "node:events";
import {
  closeDb,
  createAgent,
  createScheduledTask,
  getDb,
  getScheduledTaskById,
  getScheduledTasks,
  initDb,
  updateScheduledTask,
} from "/workspace/agent-swarm/src/be/db";
import { runScheduleNow, startScheduler, stopScheduler } from "/workspace/agent-swarm/src/scheduler/scheduler";
import { handleSchedules } from "/workspace/agent-swarm/src/http/schedules";
import { registerCreateScheduleTool } from "/workspace/agent-swarm/src/tools/schedules/create-schedule";
import { registerListSchedulesTool } from "/workspace/agent-swarm/src/tools/schedules/list-schedules";
import { registerUpdateScheduleTool } from "/workspace/agent-swarm/src/tools/schedules/update-schedule";

const TEST_DB_PATH = "./spec-one-time-schedules.sqlite";
const ISO_NOW = () => new Date().toISOString();

// A call is rejected when the tool reports an error, a failed result, or an error message.
const rejected = (res: { content: { text: string }[]; isError?: boolean; structuredContent?: { success?: boolean } }) =>
  res.isError === true || res.structuredContent?.success === false || /error|invalid|cannot|must|require/i.test(res.content[0]?.text ?? "");

let agentId: string;
let seq = 0;
const uniq = (base: string) => `${base}-${Date.now()}-${++seq}`;

async function waitFor(check: () => boolean, timeoutMs = 4000): Promise<boolean> {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    if (check()) return true;
    await new Promise((r) => setTimeout(r, 25));
  }
  return check();
}

function tasksForSchedule(scheduleId: string): number {
  const row = getDb()
    .prepare<{ c: number }, [string]>("SELECT COUNT(*) AS c FROM agent_tasks WHERE scheduleId = ?")
    .get(scheduleId);
  return row?.c ?? 0;
}

beforeAll(async () => {
  try {
    await unlink(TEST_DB_PATH);
  } catch {
    // none
  }
  initDb(TEST_DB_PATH);
  agentId = createAgent({ name: "Spec One-Time Agent", isLead: false, status: "idle" }).id;
});

afterAll(async () => {
  stopScheduler();
  closeDb();
  for (const suffix of ["", "-wal", "-shm"]) {
    try {
      await unlink(`${TEST_DB_PATH}${suffix}`);
    } catch {
      // none
    }
  }
});

describe("Spec one-time: schema", () => {
  test("[feature] scheduled_tasks has scheduleType NOT NULL defaulting to 'recurring'", () => {
    const cols = getDb().prepare<{ name: string; notnull: number; dflt_value: string | null }, []>(
      "PRAGMA table_info(scheduled_tasks)",
    ).all();
    const col = cols.find((c) => c.name === "scheduleType");
    expect(col).toBeDefined();
    expect(col!.notnull).toBe(1);
    expect(col!.dflt_value).toBe("'recurring'");
  });

  test("[feature] a one-time schedule needs no cronExpression or intervalMs", () => {
    const s = createScheduledTask({
      name: uniq("one-time-no-cron"),
      taskTemplate: "x",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() + 60_000).toISOString(),
    } as Parameters<typeof createScheduledTask>[0]);
    const row = getScheduledTaskById(s.id);
    expect(row).not.toBeNull();
    expect((row as { scheduleType?: string }).scheduleType).toBe("one_time");
  });

  test("[feature] an unknown scheduleType value is rejected", () => {
    expect(() =>
      createScheduledTask({
        name: uniq("bad-type"),
        taskTemplate: "x",
        cronExpression: "0 9 * * *",
        scheduleType: "weekly",
      } as unknown as Parameters<typeof createScheduledTask>[0]),
    ).toThrow();
  });

  test("[feature] a schedule created without scheduleType is 'recurring'", () => {
    const s = createScheduledTask({ name: uniq("default-type"), taskTemplate: "x", cronExpression: "0 9 * * *" });
    expect((getScheduledTaskById(s.id) as { scheduleType?: string }).scheduleType).toBe("recurring");
  });

  test("[control] a recurring schedule still requires cronExpression or intervalMs", () => {
    expect(() => createScheduledTask({ name: uniq("recurring-no-trigger"), taskTemplate: "x" })).toThrow();
  });
});

describe("Spec one-time: scheduler execution", () => {
  test("[feature] executing a due one-time schedule creates one task and auto-disables it", async () => {
    const s = createScheduledTask({
      name: uniq("exec-once"),
      taskTemplate: "do it once",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() - 1000).toISOString(),
      targetAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    startScheduler(50);
    const done = await waitFor(() => getScheduledTaskById(s.id)?.enabled === false);
    stopScheduler();
    expect(done).toBe(true);
    const row = getScheduledTaskById(s.id)!;
    expect(row.enabled).toBe(false);
    expect(row.lastRunAt).toBeTruthy();
    expect(row.nextRunAt).toBeFalsy();
    expect(tasksForSchedule(s.id)).toBe(1);
  });

  test("[feature] an auto-disabled one-time schedule does not run again", async () => {
    const s = createScheduledTask({
      name: uniq("no-rerun"),
      taskTemplate: "once",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() - 1000).toISOString(),
      targetAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    startScheduler(50);
    await waitFor(() => getScheduledTaskById(s.id)?.enabled === false);
    await new Promise((r) => setTimeout(r, 300));
    stopScheduler();
    expect(tasksForSchedule(s.id)).toBe(1);
  });

  test("[feature] a one-time schedule whose execution fails is disabled on the first failure, without backoff", async () => {
    // Fault injection in the test database only: task inserts for this marker template are aborted.
    const marker = "SPEC-INJECT-FAILURE";
    getDb().run(
      `CREATE TRIGGER IF NOT EXISTS spec_inject_failure BEFORE INSERT ON agent_tasks
       WHEN NEW.task = '${marker}' BEGIN SELECT RAISE(ABORT, 'spec injected failure'); END;`,
    );
    try {
      const s = createScheduledTask({
        name: uniq("fail-once"),
        taskTemplate: marker,
        scheduleType: "one_time",
        nextRunAt: new Date(Date.now() - 1000).toISOString(),
        targetAgentId: agentId,
      } as Parameters<typeof createScheduledTask>[0]);
      startScheduler(50);
      const done = await waitFor(() => getScheduledTaskById(s.id)?.enabled === false);
      stopScheduler();
      expect(done).toBe(true);
      const row = getScheduledTaskById(s.id)!;
      expect(row.enabled).toBe(false);
      expect(row.consecutiveErrors ?? 0).toBeGreaterThanOrEqual(1);
      expect(row.lastErrorMessage).toBeTruthy();
      // No backoff: the failed one-time schedule must not be retried at a future time.
      expect(row.nextRunAt == null || new Date(row.nextRunAt).getTime() <= Date.now()).toBe(true);
      expect(tasksForSchedule(s.id)).toBe(0);
    } finally {
      stopScheduler();
      getDb().run("DROP TRIGGER IF EXISTS spec_inject_failure");
    }
  });

  test("[feature] a missed one-time schedule fires once on recovery and auto-disables", async () => {
    const s = createScheduledTask({
      name: uniq("recover-once"),
      taskTemplate: "missed",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() - 120_000).toISOString(), // missed by two minutes
      targetAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    startScheduler(50);
    await waitFor(() => getScheduledTaskById(s.id)?.enabled === false);
    await new Promise((r) => setTimeout(r, 300));
    stopScheduler();
    const row = getScheduledTaskById(s.id)!;
    expect(row.enabled).toBe(false);
    expect(row.nextRunAt).toBeFalsy();
    expect(tasksForSchedule(s.id)).toBe(1);
    // Existing behaviour: catch-up runs are tagged 'recovered'. Only the recovery path produces this tag.
    const tags = getDb()
      .prepare<{ tags: string }, [string]>("SELECT tags FROM agent_tasks WHERE scheduleId = ?")
      .get(s.id)?.tags;
    expect(JSON.parse(tags ?? "[]")).toContain("recovered");
  });

  test("[feature] a manual run of a one-time schedule marks it completed", async () => {
    const s = createScheduledTask({
      name: uniq("manual-once"),
      taskTemplate: "manual",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() + 3_600_000).toISOString(),
      targetAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    await runScheduleNow(s.id);
    const row = getScheduledTaskById(s.id)!;
    expect(row.enabled).toBe(false);
    expect(row.nextRunAt).toBeFalsy();
  });

  test("[control] a due recurring schedule is still rescheduled after execution", async () => {
    const s = createScheduledTask({
      name: uniq("recurring-resched"),
      taskTemplate: "every minute",
      cronExpression: "* * * * *",
      nextRunAt: new Date(Date.now() - 1000).toISOString(),
      targetAgentId: agentId,
    });
    startScheduler(50);
    const done = await waitFor(() => (getScheduledTaskById(s.id)?.lastRunAt ?? null) !== null);
    stopScheduler();
    expect(done).toBe(true);
    const row = getScheduledTaskById(s.id)!;
    expect(row.enabled).toBe(true);
    expect(row.nextRunAt).toBeTruthy();
    expect(new Date(row.nextRunAt as string).getTime()).toBeGreaterThan(Date.now() - 1000);
  });
});

function fakeReq(method: string, body?: unknown): IncomingMessage {
  const req = new EventEmitter() as unknown as IncomingMessage & AsyncIterable<Buffer>;
  const payload = body === undefined ? [] : [Buffer.from(JSON.stringify(body))];
  (req as unknown as { method: string }).method = method;
  (req as unknown as { [Symbol.asyncIterator]: () => AsyncIterator<Buffer> })[Symbol.asyncIterator] = async function* () {
    for (const p of payload) yield p;
  };
  return req;
}

function fakeRes(): { res: ServerResponse; out: { status: number; body: unknown } } {
  const out = { status: 0, body: undefined as unknown };
  const res = {
    writeHead(status: number) {
      out.status = status;
      return this;
    },
    setHeader() {},
    end(data?: string) {
      out.body = data ? JSON.parse(data) : undefined;
    },
  } as unknown as ServerResponse;
  return { res, out };
}

async function httpCall(method: string, path: string, body?: unknown, query = "") {
  const { res, out } = fakeRes();
  const segments = path.split("/").filter(Boolean);
  await handleSchedules(fakeReq(method, body), res, segments, new URLSearchParams(query), undefined);
  return out;
}

describe("Spec one-time: HTTP API", () => {
  // Note: the base repository has no HTTP list endpoint (only GET /api/schedules/:id).
  // The plan makes the list filter conditional on one existing, so list filtering is tested via list-schedules.
  test("[feature] POST creates a one-time schedule from delayMs and returns 201", async () => {
    const name = uniq("http-delay");
    const out = await httpCall("POST", "/api/schedules", {
      name,
      taskTemplate: "later",
      scheduleType: "one_time",
      delayMs: 60_000,
    });
    expect(out.status).toBe(201);
    const row = getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name) as
      | (ReturnType<typeof getScheduledTasks>[number] & { scheduleType?: string })
      | undefined;
    expect(row).toBeDefined();
    expect(row!.scheduleType).toBe("one_time");
    const delta = new Date(row!.nextRunAt as string).getTime() - Date.now();
    expect(delta).toBeGreaterThan(50_000);
    expect(delta).toBeLessThan(70_000);
  });

  test("[feature] POST rejects one_time combined with cronExpression with 400", async () => {
    const name = uniq("http-bad-combo");
    const out = await httpCall("POST", "/api/schedules", {
      name,
      taskTemplate: "bad",
      scheduleType: "one_time",
      delayMs: 60_000,
      cronExpression: "0 9 * * *",
    });
    expect(out.status).toBe(400);
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeUndefined();
  });
});

describe("Spec one-time: MCP create-schedule", () => {
  type Handler = (args: Record<string, unknown>, meta: unknown) => Promise<{ content: { text: string }[]; isError?: boolean }>;
  let handler: Handler;
  beforeAll(() => {
    const captured: Record<string, Handler> = {};
    const fakeServer = {
      registerTool(name: string, _config: unknown, cb: Handler) {
        captured[name] = cb;
      },
    };
    registerCreateScheduleTool(fakeServer as never);
    handler = captured["create-schedule"];
  });

  // Evaluated per call: agentId is assigned in beforeAll, after describe bodies run.
  const meta = () => ({ requestInfo: { headers: { "x-agent-id": agentId } } });


  test("[feature] create-schedule with scheduleType one_time and delayMs computes nextRunAt about delayMs ahead", async () => {
    const name = uniq("mcp-delay");
    await handler({ name, taskTemplate: "later", scheduleType: "one_time", delayMs: 60_000 }, meta());
    const row = getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name);
    expect(row).toBeDefined();
    const delta = new Date(row!.nextRunAt as string).getTime() - Date.now();
    expect(delta).toBeGreaterThan(50_000);
    expect(delta).toBeLessThan(70_000);
  });

  // Non-discriminating on base: base rejects every one-time request for lacking a cron expression.
  test("[rejection] create-schedule rejects one_time with a runAt in the past", async () => {
    const name = uniq("mcp-past");
    const res = await handler(
      { name, taskTemplate: "x", scheduleType: "one_time", runAt: new Date(Date.now() - 60_000).toISOString() },
      meta(),
    );
    expect(rejected(res)).toBe(true);
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeUndefined();
  });

  test("[feature] create-schedule with scheduleType one_time and a future runAt stores nextRunAt equal to runAt", async () => {
    const name = uniq("mcp-runat");
    const runAt = new Date(Date.now() + 3_600_000).toISOString();
    await handler({ name, taskTemplate: "later", scheduleType: "one_time", runAt }, meta());
    const row = getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name);
    expect(row).toBeDefined();
    expect(new Date(row!.nextRunAt as string).toISOString()).toBe(runAt);
  });

  test("[rejection] create-schedule rejects a one_time schedule that gives neither delayMs nor runAt", async () => {
    const name = uniq("mcp-neither");
    const res = await handler({ name, taskTemplate: "x", scheduleType: "one_time" }, meta());
    expect(rejected(res)).toBe(true);
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeUndefined();
  });

  test("[rejection] create-schedule rejects a one_time schedule that gives both delayMs and runAt", async () => {
    const name = uniq("mcp-both");
    const res = await handler(
      {
        name,
        taskTemplate: "x",
        scheduleType: "one_time",
        delayMs: 60_000,
        runAt: new Date(Date.now() + 3_600_000).toISOString(),
      },
      meta(),
    );
    expect(rejected(res)).toBe(true);
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeUndefined();
  });

  test("[feature] create-schedule rejects one_time combined with cronExpression", async () => {
    const name = uniq("mcp-combo");
    const res = await handler(
      { name, taskTemplate: "x", scheduleType: "one_time", delayMs: 60_000, cronExpression: "0 9 * * *" },
      meta(),
    );
    expect(rejected(res)).toBe(true);
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeUndefined();
  });

  test("[feature] create-schedule rejects delayMs for a recurring schedule", async () => {
    const name = uniq("mcp-recurring-delay");
    const res = await handler({ name, taskTemplate: "x", cronExpression: "0 9 * * *", delayMs: 60_000 }, meta());
    expect(rejected(res)).toBe(true);
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeUndefined();
  });

  test("[control] create-schedule still creates a recurring schedule with cronExpression", async () => {
    const name = uniq("mcp-recurring-ok");
    await handler({ name, taskTemplate: "x", cronExpression: "0 9 * * *" }, meta());
    expect(getScheduledTasks({ hideCompleted: false }).find((s) => s.name === name)).toBeDefined();
  });
});

describe("Spec one-time: MCP list-schedules", () => {
  type ListHandler = (args: Record<string, unknown>, meta: unknown) => Promise<unknown>;
  let listHandler: ListHandler;
  beforeAll(() => {
    const captured: Record<string, ListHandler> = {};
    registerListSchedulesTool({
      registerTool(name: string, _config: unknown, cb: ListHandler) {
        captured[name] = cb;
      },
    } as never);
    listHandler = captured["list-schedules"]!;
  });

  const meta = () => ({ requestInfo: { headers: { "x-agent-id": agentId } } });

  function executedOneTime(name: string) {
    const s = createScheduledTask({
      name,
      taskTemplate: "done",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() - 1000).toISOString(),
      targetAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    updateScheduledTask(s.id, { enabled: false, lastRunAt: ISO_NOW(), nextRunAt: null });
    return name;
  }

  test("[feature] list-schedules hides executed one-time schedules by default", async () => {
    const name = executedOneTime(uniq("list-done-default"));
    const res = await listHandler({}, meta());
    expect(JSON.stringify(res)).not.toContain(name);
  });

  test("[feature] list-schedules with hideCompleted=false shows executed one-time schedules", async () => {
    const name = executedOneTime(uniq("list-done-shown"));
    const res = await listHandler({ hideCompleted: false }, meta());
    expect(JSON.stringify(res)).toContain(name);
  });

  test("[feature] list-schedules with scheduleType=one_time returns only one-time schedules", async () => {
    const oneTime = executedOneTime(uniq("list-type-one"));
    const recurring = createScheduledTask({ name: uniq("list-type-rec"), taskTemplate: "r", cronExpression: "0 9 * * *" });
    const res = JSON.stringify(await listHandler({ scheduleType: "one_time", hideCompleted: false }, meta()));
    expect(res).toContain(oneTime);
    expect(res).not.toContain(recurring.name);
  });
});

describe("Spec one-time: MCP update-schedule", () => {
  type UpdHandler = (args: Record<string, unknown>, meta: unknown) => Promise<{ content: { text: string }[]; isError?: boolean; structuredContent?: { success?: boolean } }>;
  let updHandler: UpdHandler;
  beforeAll(() => {
    const captured: Record<string, UpdHandler> = {};
    registerUpdateScheduleTool({
      registerTool(name: string, _config: unknown, cb: UpdHandler) {
        captured[name] = cb;
      },
    } as never);
    updHandler = captured["update-schedule"]!;
  });

  const meta = () => ({ requestInfo: { headers: { "x-agent-id": agentId } } });


  test("[feature] update-schedule does not change scheduleType of an existing one-time schedule", async () => {
    const s = createScheduledTask({
      name: uniq("upd-type"),
      taskTemplate: "x",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() + 3_600_000).toISOString(),
      targetAgentId: agentId,
      // Creator set so that only the one-time rule (not the authorization check) can reject updates.
      createdByAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    await updHandler({ scheduleId: s.id, scheduleType: "recurring", cronExpression: "0 9 * * *" } as Record<string, unknown>, meta());
    expect((getScheduledTaskById(s.id) as { scheduleType?: string }).scheduleType).toBe("one_time");
  });

  test("[feature] update-schedule rejects changes to a one-time schedule that has already executed", async () => {
    const s = createScheduledTask({
      name: uniq("upd-done"),
      taskTemplate: "original",
      scheduleType: "one_time",
      nextRunAt: new Date(Date.now() - 1000).toISOString(),
      targetAgentId: agentId,
      // Creator set so that only the one-time rule (not the authorization check) can reject updates.
      createdByAgentId: agentId,
    } as Parameters<typeof createScheduledTask>[0]);
    updateScheduledTask(s.id, { enabled: false, lastRunAt: ISO_NOW(), nextRunAt: null });
    const res = await updHandler({ scheduleId: s.id, taskTemplate: "changed" }, meta());
    expect(rejected(res)).toBe(true);
    expect(getScheduledTaskById(s.id)!.taskTemplate).toBe("original");
  });
});
