// Keep bounded tool results in Pi's transcript before its compactor sees them.
import { mkdtemp, writeFile } from "node:fs/promises";
import { join } from "node:path";
import {
  createEditToolDefinition, createReadToolDefinition, createWriteToolDefinition,
} from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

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
  const edit = createEditToolDefinition(process.cwd());
  const read = createReadToolDefinition(process.cwd());
  const write = createWriteToolDefinition(process.cwd());
  let previousReadFailed = false;
  pi.registerTool({
    ...read,
    description: "Inspect a page of text when requested or when you need to discover the content. " +
      "If the requested edit already specifies both texts, use edit directly. " +
      "Use offset and limit to continue a larger file.",
    parameters: Type.Object({
      ...read.parameters.properties,
      offset: Type.Optional(Type.Union([Type.Number(), Type.String()], {
        description: "Positive one-based line number, as an integer or decimal string. Other values return an error.",
      })),
    }),
  });
  pi.registerTool({
    ...edit,
    description: "Read the file internally, check the old text occurs exactly once, and replace it while " +
      "preserving all surrounding content. Use the given old text directly, including when it is only a " +
      "word or substring. Call this tool first when the path and both texts are given. If the match fails " +
      "or is ambiguous, inspect the file to recover. Batch non-overlapping replacements against the " +
      "original file. For small edits, the success receipt includes the diff.",
    async execute(...args) {
      const result = await edit.execute(...args);
      const diff = result.details?.diff;
      if (!diff) return result;
      const receipt = result.content[0].text + " All text outside the replacements was preserved. " +
        "The diff confirms the completed replacement.\n\n" + diff;
      if (Buffer.byteLength(receipt) > RESULT_BYTES) return result;
      return { ...result, content: [{ type: "text", text: receipt }] };
    },
  });
  pi.registerTool({
    ...write,
    parameters: Type.Object({
      ...write.parameters.properties,
      finalNewline: Type.Optional(Type.Boolean({
        description: "Ensure the content ends with a newline. Set true when the request requires it.",
      })),
    }),
    async execute(id, { path, content, finalNewline }, signal, onUpdate, ctx) {
      if (finalNewline && !content.endsWith("\n")) content += "\n";
      const result = await write.execute(id, { path, content }, signal, onUpdate, ctx);
      const newline = content.endsWith("\n") ? "present" : "absent";
      return {
        ...result,
        content: result.content.map((part) => part.type === "text" ? {
          ...part, text: part.text + ` (${Buffer.byteLength(content)} bytes, final newline ${newline})`,
        } : part),
      };
    },
  });

  pi.on("tool_call", (event) => {
    if (event.toolName !== "read") return;
    const offset = event.input.offset;
    if (typeof offset === "string" && /^\d+$/.test(offset)) event.input.offset = Number(offset);
    for (const field of ["offset", "limit"]) {
      const value = event.input[field];
      if (value !== undefined && (!Number.isSafeInteger(value) || value < 1)) {
        return { block: true, reason: "Read " + field + " must be a positive integer. Use offset=1 or omit it for the first line." };
      }
    }
    event.input.limit = Math.min(event.input.limit ?? READ_LINES, READ_LINES);
  });

  pi.on("tool_result", async (event) => {
    const recoveredRead = event.toolName === "read" && !event.isError && previousReadFailed;
    previousReadFailed = event.toolName === "read" && event.isError;
    const text = event.content.filter((part) => part.type === "text").map((part) => part.text).join("\n");
    const bytes = Buffer.from(text);
    if (bytes.length <= RESULT_BYTES) {
      if (recoveredRead) {
        const status = "Read succeeded after the previous error. Use the result below directly for the requested read.";
        if (bytes.length + Buffer.byteLength(status) + 1 <= RESULT_BYTES) {
          return { content: [{ type: "text", text: status }, ...event.content] };
        }
      }
      return;
    }
    const preview = event.toolName === "read" && !event.isError
      ? readPreview(bytes, Number(event.input.offset ?? 1))
      : await shellPreview(text, bytes, event.details);
    return {
      content: [{ type: "text", text: preview }],
      details: { ...event.details, contextBudgeted: true },
    };
  });
}
