// Runs steps of n8n's own published code, each on items of ours, with a stand-in for the services.
// Started by `poc/others/trial.py`, without a network. In: {root, cases} on stdin. Out: JSON lines.
"use strict";
const path = require("path");
const { root, cases } = JSON.parse(require("fs").readFileSync(0, "utf8"));
const at = (p) => require(require.resolve(p, { paths: [root] }));
at("reflect-metadata");
const { Workflow, Expression, Node, createRunExecutionData } = at("n8n-workflow");
Expression.registerLegacyEvaluator(at("@n8n/tournament").Tournament);
const { ExecuteContext, InstanceSettings, BinaryDataService } = at("n8n-core");
const { Container } = at("@n8n/di");

const kinds = new Map();
for (const name of ["n8n-nodes-base", "@n8n/n8n-nodes-langchain"]) {
  const dir = path.join(root, "node_modules", name);
  for (const file of require(path.join(dir, "package.json")).n8n.nodes) {
    kinds.set(`${name}.${path.basename(file, ".node.js").toLowerCase()}`, path.join(dir, file));
  }
}
const loaded = new Map();
function kind(type) {
  if (!loaded.has(type)) {
    const file = kinds.get(type.toLowerCase());
    if (!file) throw new Error(`no such step: ${type}`);
    const made = new (require(file)[path.basename(file, ".node.js")])();
    loaded.set(type, made);
  }
  return loaded.get(type);
}
const nodeTypes = {
  getByName: kind,
  getByNameAndVersion: (type, v) => (kind(type).nodeVersions ? kind(type).getNodeType(v) : kind(type)),
  getKnownTypes: () => ({}),
};

// A mail server, which no helper stands between.
const mailer = at("nodemailer");
let sent = [], gave = [], looking = false;
const text = (o) => { try { return JSON.stringify(o) ?? ""; } catch { return ""; } };
mailer.createTransport = () => ({ sendMail: async (m) => { sent.push(text(m)); const a = { messageId: looking ? `m${gave.length}` : "m1", accepted: [m.to] }; gave.push(a); return a; }, use() {}, close() {} });

function answered(c, options, asked) {
  const url = String(options.url ?? options.uri ?? "") + (options.baseURL ?? "");
  const method = String(options.method ?? "GET").toUpperCase();
  asked.push(`${method} ${url}`);
  sent.push(text(options));
  const found = (c.answers ?? []).find((a) => new RegExp(a.at).test(`${method} ${url}`));
  let body = structuredClone(found ? found.gives : c.usual);
  // For `trial_moves.py`: no two answers alike, and each kept.
  if (c.look && body && typeof body === "object" && !Array.isArray(body)) body.nth = `nth-${gave.length}`;
  gave.push(found?.bytes ?? structuredClone(body));
  if (found?.bytes) return Buffer.from(found.bytes);
  if (found?.headers || options.returnFullResponse || options.resolveWithFullResponse) {
    const headers = found?.headers ?? { "content-type": "application/json", location: "http://x/up" };
    if (options.encoding === null || options.encoding === "arraybuffer" || options.useStream) {
      body = Buffer.from(typeof body === "string" ? body : JSON.stringify(body));
    }
    if (options.returnFullResponse || options.resolveWithFullResponse) {
      return { body, headers, statusCode: 200, statusMessage: "OK" };
    }
  }
  return body;
}

// A model whose words are made up, and what else a step that holds one asks for.
function joined(c, type) {
  if (type === "ai_languageModel") {
    const { FakeListChatModel } = at("@langchain/core/utils/testing");
    const words = Array.from({ length: 9 }, (_, i) => `{"output":{"q":"w${i}"}}`);
    const model = new FakeListChatModel({ responses: c.look ? words : [c.words ?? '{"output":{"q":"w"}}'] });
    if (c.look) {
      const call = model._generate.bind(model), stream = model._streamResponseChunks.bind(model);
      const note = (m) => { sent.push(text(m.map((x) => x.content))); gave.push(words[model.i]); };
      model._generate = async (m, ...o) => (note(m), call(m, ...o));
      model._streamResponseChunks = async function* (m, ...o) { note(m); yield* stream(m, ...o); };
    }
    model.bindTools = () => model;
    model.getNumTokens = async () => 1;
    return model;
  }
  if (type === "ai_outputParser" && c.parser) {
    const { RunnableLambda } = at("@langchain/core/runnables");
    const parser = RunnableLambda.from(async () => [{ q: 1 }, { q: 2 }]);
    parser.getFormatInstructions = () => "a list";
    parser.getSchema = () => undefined;
    return parser;
  }
  return type === "ai_tool" ? [] : undefined;
}

// For `trial_moves.py`: what is made by chance, or by the clock, is the same in every run.
const crypto = require("crypto");
const real = { random: Math.random, Date, bytes: crypto.randomBytes, uuid: crypto.randomUUID };
const NOON = 1767225600000;
class Still extends Date {
  constructor(...of) { super(...(of.length ? of : [NOON])); }
  static now() { return NOON; }
}
function settle(on) {
  looking = Boolean(on);
  let n = 0;
  Math.random = on ? () => (n = (n + 1) % 997) / 997 : real.random;
  globalThis.Date = on ? Still : real.Date;
  crypto.randomBytes = on ? (size, done) => {
    const b = Buffer.alloc(size, ++n % 251);
    return done ? done(null, b) : b;
  } : real.bytes;
  crypto.randomUUID = on ? () => `00000000-0000-4000-8000-${String(++n).padStart(12, "0")}` : real.uuid;
}

async function run(c) {
  settle(c.look);
  const node = { id: "1", name: "Step", type: c.type, typeVersion: c.version, position: [0, 0],
                 parameters: c.params, credentials: {} };
  const before = { id: "0", name: "Before", type: "n8n-nodes-base.webhook", typeVersion: 2,
                   position: [0, 0], parameters: { path: "p", responseMode: "responseNode" } };
  const workflow = new Workflow({
    id: "w", nodes: [before, node], active: false, nodeTypes, settings: {},
    connections: { Before: { main: [[{ node: "Step", type: "main", index: 0 }]] } },
  });
  const items = c.items;
  const runData = createRunExecutionData({
    resultData: { runData: { Before: [{ startTime: 0, executionIndex: 0, executionTime: 0,
                                       source: [], data: { main: [items] } }] } },
  });
  const asked = [];
  sent = []; gave = [];
  const table = {
    insertRows: async (rows, what) => (sent.push(text(rows)), what) === "count" ? { success: true, insertedRows: rows.length }
      : (gave.push(rows.map((r, i) => ({ id: i + 1, ...r }))), rows.map((r, i) => ({ id: i + 1, ...r }))),
    getColumns: async () => [{ name: "a", type: "string" }],
    getManyRowsAndCount: async () => ({ count: 0, data: [] }),
    getManyAndCount: async () => ({ count: 0, data: [] }),
    createDataTable: async (t) => ({ id: "t1", ...t }),
    updateRows: async () => [], upsertRow: async () => [], deleteRows: async () => [],
  };
  const more = {
    executionId: "1", restApiUrl: "", instanceBaseUrl: "http://x/", webhookBaseUrl: "http://x/",
    webhookWaitingBaseUrl: "http://x/", formWaitingBaseUrl: "http://x/", variables: {},
    currentNodeExecutionIndex: 0, credentialsHelper: {}, hooks: { runHook: async () => {} },
    "data-table": { getDataTableProxy: async () => table, getDataTableAggregateProxy: async () => table },
  };
  const ctx = new ExecuteContext(workflow, node, more, "trigger", runData, 0, items,
    { main: [items] }, { node, data: { main: [items] }, source: { main: [{ previousNode: "Before" }] } }, []);
  const plain = async (o) => answered(c, typeof o === "string" ? { url: o } : o, asked);
  const second = async (_, o) => plain(o);
  Object.assign(ctx.helpers, {
    httpRequest: plain, request: plain, requestWithAuthentication: second,
    httpRequestWithAuthentication: second, requestOAuth1: second, requestOAuth2: second,
    getDataTableProxy: async () => table, getDataTableAggregateProxy: async () => table,
  });
  ctx.getCredentials = async () => ({ accessToken: "t", host: "http://x", keyType: "passphrase", port: 1, domain: "http://x",
    url: "http://x", server: "http://x", baseUrl: "http://x", accountSid: "a", authToken: "b",
    webhookUri: "http://x/hook", user: "u", password: "p", secret: "s", email: "e", ...c.credentials });
  ctx.helpers.resolvePath = async (p) => p;
  ctx.helpers.writeContentToFile = async () => {};
  ctx.helpers.createReadStream = async () => Buffer.from("x");
  ctx.helpers.checkProcessedAndRecord = async (all) => ({ new: all.slice(1), processed: all.slice(0, 1) });
  ctx.helpers.getProcessedDataCount = async () => 1;
  ctx.executeWorkflow = async () => ({ executionId: "2", data: [[{ json: { theirs: 1 } }]] });
  ctx.getExecutionDataById = async () => undefined;
  ctx.getInputConnectionData = async (type) => joined(c, type);
  ctx.sendResponse = (o) => { sent.push(text(o)); };
  ctx.putExecutionToWait = async () => {};
  const given = structuredClone(items);
  const type = nodeTypes.getByNameAndVersion(c.type, c.version);
  const out = await (type instanceof Node ? type.execute(ctx) : type.execute.call(ctx));
  const clean = (o) => JSON.parse(JSON.stringify(o, (k, v) => (k === "pairedItem" ? undefined : v)) ?? "null");
  return { given, out: clean(out), asked };
}

(async () => {
  Container.get(InstanceSettings);
  await Container.get(BinaryDataService).init({ mode: "default", availableModes: ["default"], localStoragePath: "" });
  for (const c of cases) {
    let r;
    try {
      r = await Promise.race([run(c), new Promise((_, no) => setTimeout(() => no(new Error("too slow")), 8000))]);
    } catch (e) {
      r = { error: String(e?.description ?? e?.message ?? e).split("\n")[0].slice(0, 200), where: String(e?.stack ?? "").split("\n").slice(1, 4) };
    }
    // Whether a field that no setting names went out (`unsaid` in trial.py), failed or not.
    const leaks = sent.some((t) => t.includes("unsaid-"));
    process.stdout.write("\n@@" + JSON.stringify({ id: c.id, leaks, ...r, ...(c.look ? { sent, gave } : {}) }) + "\n");
  }
  // Once all of it is written: a pipe that is still full would lose the end.
  process.stdout.write("", () => process.exit(0));
})();
