// Keep bounded tool results in Pi's transcript before its compactor sees them.
import { mkdtemp, writeFile } from "node:fs/promises";
import { join } from "node:path";

const READ_LINES = 80;
const RESULT_BYTES = 2048;
const NOTICE_BYTES = 256;

function decodePrefix(bytes) {
  return new TextDecoder().decode(bytes, { stream: true });
}

function readPreview(bytes, offset) {
  const head = bytes.subarray(0, RESULT_BYTES - NOTICE_BYTES);
  const lastBreak = head.lastIndexOf(10);
  if (lastBreak < 0) {
    return decodePrefix(head) +
      "\n\n[This line exceeds the read budget. Use bash to inspect it in byte ranges.]";
  }

  const preview = head.subarray(0, lastBreak).toString("utf8");
  const nextOffset = offset + preview.split("\n").length;
  return preview + "\n\n[Read preview shortened. Continue with offset=" + nextOffset + ".]";
}

async function shellPreview(text, bytes, details) {
  let path = details?.fullOutputPath;
  if (!path && !details?.truncated) {
    try {
      const dir = await mkdtemp("/tmp/pi-local-output-");
      const output = join(dir, "output.txt");
      await writeFile(output, text, { mode: 0o600 });
      path = output;
    } catch {
      // Disk limits still leave the bounded preview available.
    }
  }

  const budget = RESULT_BYTES - NOTICE_BYTES;
  const head = decodePrefix(bytes.subarray(0, Math.floor(budget / 3)));
  let start = bytes.length - Math.floor(2 * budget / 3);
  while (start < bytes.length && (bytes[start] & 0xc0) === 0x80) start++;
  const tail = bytes.subarray(start).toString("utf8");
  const location = path ? " Captured output: " + path + "." : "";
  return head + "\n\n[Middle of tool output omitted." + location + "]\n\n" + tail;
}

export default function contextBudget(pi) {
  pi.on("tool_call", (event) => {
    if (event.toolName !== "read") return;
    for (const field of ["offset", "limit"]) {
      const value = event.input[field];
      if (value !== undefined && (!Number.isSafeInteger(value) || value < 1)) {
        return { block: true, reason: "Read " + field + " must be a positive integer. Use offset=1 or omit it for the first line." };
      }
    }
    event.input.limit = Math.min(event.input.limit ?? READ_LINES, READ_LINES);
  });

  pi.on("tool_result", async (event) => {
    const text = event.content.filter((part) => part.type === "text").map((part) => part.text).join("\n");
    const bytes = Buffer.from(text);
    if (bytes.length <= RESULT_BYTES) return;
    const preview = event.toolName === "read" && !event.isError
      ? readPreview(bytes, event.input.offset ?? 1)
      : await shellPreview(text, bytes, event.details);
    return {
      content: [{ type: "text", text: preview }],
      details: { ...event.details, contextBudgeted: true },
    };
  });
}
