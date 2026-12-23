// no-ai-pull-requests/v1
// OpenCode execution guard: block PR-creation shell commands before they run.
// Canonical contract: harness/contracts/no-ai-pull-requests.v1.json.
// Python parity check: python scripts/no_pr_governance.py verify

const DENY_MESSAGE =
  "BLOCKED by repository governance (no-ai-pull-requests/v1): AI harnesses and agents " +
  "must not create pull requests in EndeavorEverlasting/EndeavorEverlasting. Expand the " +
  "existing issue work ID, create a new issue only when it adds useful distinct scope, " +
  "dispatch a code review where useful, or land verified work by direct mainline push " +
  "only after operator authorization and checks. See harness/contracts/no-ai-pull-requests.v1.json.";

const GH_PR_CREATE = /\bgh\s+pr\s+(?:create|new)\b/i;
const OTHER_PR_CREATE = /\b(?:hub\s+pull-request|glab\s+mr\s+create)\b/i;
const CREATE_PULL_REQUEST_MUTATION = /\bcreatepullrequest\b/i;
const PULLS_ENDPOINT =
  /(?:https?:\/\/[^\s"']+\/pulls|repos\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/pulls)(?=$|[\s"'?])/i;
const API_WRITE =
  /(?:^|\s)(?:(?:-X|--method)(?:\s+|=)?['"]?post\b|(?:-f|--field|--raw-field|--input|-d|--data(?:-raw|-binary)?|--post-data|--post-file)(?:\s|=|$)|(?:-f|--field|--raw-field)\S*=)/i;
const HTTP_CLIENT = /\b(?:curl|wget|invoke-restmethod|irm)\b/i;

function blockedReason(command) {
  if (typeof command !== "string" || !command.trim()) return null;
  const text = command.replace(/\\\r?\n/g, " ");
  if (GH_PR_CREATE.test(text) || OTHER_PR_CREATE.test(text)) return DENY_MESSAGE;
  if (CREATE_PULL_REQUEST_MUTATION.test(text)) return DENY_MESSAGE;
  if (API_WRITE.test(text) && PULLS_ENDPOINT.test(text)) return DENY_MESSAGE;
  if (HTTP_CLIENT.test(text) && API_WRITE.test(text) && PULLS_ENDPOINT.test(text)) {
    return DENY_MESSAGE;
  }
  return null;
}

export const NoPrGovernance = async () => ({
  "tool.execute.before": async (input, output) => {
    if (String(input?.tool ?? "").toLowerCase() !== "bash") return;
    const command = output?.args?.command;
    const reason = blockedReason(command);
    if (reason) throw new Error(reason);
  },
});

export { blockedReason };
