type PluginApi = {
  config?: Record<string, unknown>;
  registerGatewayMethod: (name: string, handler: (ctx: { respond: (ok: boolean, payload: unknown) => void }) => void) => void;
  registerTool: (
    definition: {
      name: string;
      description: string;
      parameters: Record<string, unknown>;
      execute: (_id: string, params: Record<string, unknown>) => Promise<unknown>;
    },
    options?: { optional?: boolean },
  ) => void;
};

type MailConfig = {
  apiBaseUrl: string;
  apiToken?: string;
  defaultAccountId: string;
  timeoutMs?: number;
  contractVersion?: string;
  allowDestructiveTools?: boolean;
};

const DEFAULT_TIMEOUT_MS = 15000;
const DEFAULT_CONTRACT_VERSION = "1.2.0";

function readConfig(api: PluginApi): MailConfig {
  const cfg = (api.config ?? {}) as MailConfig;
  return {
    apiBaseUrl: cfg.apiBaseUrl,
    apiToken: cfg.apiToken,
    defaultAccountId: cfg.defaultAccountId,
    timeoutMs: cfg.timeoutMs ?? DEFAULT_TIMEOUT_MS,
    contractVersion: cfg.contractVersion ?? DEFAULT_CONTRACT_VERSION,
    allowDestructiveTools: cfg.allowDestructiveTools ?? false,
  };
}

async function callApi(
  api: PluginApi,
  path: string,
  method: "GET" | "POST",
  body?: Record<string, unknown>,
): Promise<unknown> {
  const cfg = readConfig(api);
  if (!cfg.apiBaseUrl || !cfg.defaultAccountId) {
    throw new Error("Mail Manager plugin is missing required config values");
  }

  const url = new URL(path, cfg.apiBaseUrl).toString();
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), cfg.timeoutMs ?? DEFAULT_TIMEOUT_MS);

  try {
    const headers: Record<string, string> = {
      "content-type": "application/json",
    };
    if (cfg.apiToken) {
      headers.authorization = `Bearer ${cfg.apiToken}`;
    }

    const response = await fetch(url, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });

    const text = await response.text();
    const payload = text ? JSON.parse(text) : {};
    if (!response.ok) {
      throw new Error(`Mail API error ${response.status}: ${text}`);
    }

    return payload;
  } finally {
    clearTimeout(timeout);
  }
}

function textResult(label: string, payload: unknown): { content: Array<{ type: "text"; text: string }>; structuredContent: unknown } {
  return {
    content: [
      {
        type: "text",
        text: `${label}: ${JSON.stringify(payload, null, 2)}`,
      },
    ],
    structuredContent: payload,
  };
}

export default function register(api: PluginApi): void {
  api.registerGatewayMethod("mailmanager.status", ({ respond }) => {
    const cfg = readConfig(api);
    respond(true, {
      ok: true,
      pluginId: "mailmanager",
      contractVersion: cfg.contractVersion,
      configured: Boolean(cfg.apiBaseUrl && cfg.defaultAccountId),
    });
  });

  api.registerTool({
    name: "mail_runtime_status",
    description: "Check Mail Manager API readiness before running mailbox actions.",
    parameters: {
      type: "object",
      additionalProperties: false,
      properties: {},
      required: [],
    },
    async execute() {
      const payload = await callApi(api, "/v1/readiness", "GET");
      return textResult("mail_runtime_status", payload);
    },
  });

  api.registerTool({
    name: "mail_insights",
    description: "Fetch current mailbox insight metrics for an account.",
    parameters: {
      type: "object",
      additionalProperties: false,
      properties: {
        account_id: { type: "string" },
      },
      required: [],
    },
    async execute(_id, params) {
      const cfg = readConfig(api);
      const accountId = (params.account_id as string) || cfg.defaultAccountId;
      const payload = await callApi(api, `/v1/insights?account_id=${encodeURIComponent(accountId)}`, "GET");
      return textResult("mail_insights", payload);
    },
  });

  api.registerTool({
    name: "mail_bulk_preview",
    description: "Preview a bulk mailbox action and return estimated impact.",
    parameters: {
      type: "object",
      additionalProperties: false,
      properties: {
        account_id: { type: "string" },
        operation: {
          type: "string",
          enum: ["archive", "delete", "move", "mark_read", "mark_unread"],
        },
        filter: {
          type: "object",
          additionalProperties: false,
          properties: {
            sender: { type: "string" },
            sender_domain: { type: "string" },
            older_than_days: { type: "integer", minimum: 1 },
            folder: { type: "string" },
            category: { type: "string" },
          },
        },
        target_folder: { type: "string" },
      },
      required: ["operation", "filter"],
    },
    async execute(_id, params) {
      const cfg = readConfig(api);
      const payload = await callApi(api, "/v1/bulk/preview", "POST", {
        skill_contract_version: cfg.contractVersion,
        account_id: (params.account_id as string) || cfg.defaultAccountId,
        operation: params.operation,
        filter: params.filter,
        target_folder: params.target_folder,
      });
      return textResult("mail_bulk_preview", payload);
    },
  });

  api.registerTool(
    {
      name: "mail_bulk_execute",
      description: "Execute an approved bulk mailbox action from a preview id.",
      parameters: {
        type: "object",
        additionalProperties: false,
        properties: {
          preview_operation_id: { type: "string" },
          confirmation_token: { type: "string" },
          idempotency_key: { type: "string" },
        },
        required: ["preview_operation_id", "confirmation_token"],
      },
      async execute(_id, params) {
        const cfg = readConfig(api);
        if (!cfg.allowDestructiveTools) {
          throw new Error("mail_bulk_execute is disabled by config: allowDestructiveTools=false");
        }

        const payload = await callApi(api, "/v1/bulk/execute", "POST", {
          skill_contract_version: cfg.contractVersion,
          preview_operation_id: params.preview_operation_id,
          confirmation_token: params.confirmation_token,
          idempotency_key: (params.idempotency_key as string) || _id,
        });
        return textResult("mail_bulk_execute", payload);
      },
    },
    { optional: true },
  );

  api.registerTool(
    {
      name: "mail_folder_create",
      description: "Create a new folder/label for mailbox organization.",
      parameters: {
        type: "object",
        additionalProperties: false,
        properties: {
          account_id: { type: "string" },
          folder_name: { type: "string" },
        },
        required: ["folder_name"],
      },
      async execute(_id, params) {
        const cfg = readConfig(api);
        const payload = await callApi(api, "/v1/folders", "POST", {
          skill_contract_version: cfg.contractVersion,
          account_id: (params.account_id as string) || cfg.defaultAccountId,
          folder_name: params.folder_name,
        });
        return textResult("mail_folder_create", payload);
      },
    },
    { optional: true },
  );

  api.registerTool(
    {
      name: "mail_rule_create",
      description: "Create mailbox automation rules with explicit conditions and actions.",
      parameters: {
        type: "object",
        additionalProperties: false,
        properties: {
          account_id: { type: "string" },
          condition: { type: "object" },
          action: { type: "object" },
          enabled: { type: "boolean" },
        },
        required: ["condition", "action"],
      },
      async execute(_id, params) {
        const cfg = readConfig(api);
        const payload = await callApi(api, "/v1/rules", "POST", {
          skill_contract_version: cfg.contractVersion,
          account_id: (params.account_id as string) || cfg.defaultAccountId,
          condition: params.condition,
          action: params.action,
          enabled: params.enabled ?? true,
        });
        return textResult("mail_rule_create", payload);
      },
    },
    { optional: true },
  );
}
