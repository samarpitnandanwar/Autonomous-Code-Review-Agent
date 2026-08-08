import assert from "node:assert/strict";
import test from "node:test";

import type {
  ChatConversation,
  ChatContextSelection,
  ChatMessage,
  ChatSendMessageResponse,
} from "../types/chat.ts";

test("chat conversation list item shape", () => {
  const conversation: ChatConversation = {
    id: "11111111-1111-1111-1111-111111111111",
    user_id: "22222222-2222-2222-2222-222222222222",
    project_id: "33333333-3333-3333-3333-333333333333",
    review_id: null,
    finding_id: null,
    title: "SQL Injection Analysis",
    project_name: "Payments API",
    review_branch: null,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    message_count: 2,
  };
  assert.equal(conversation.title.includes("SQL"), true);
  assert.equal(conversation.message_count, 2);
});

test("chat context selection supports project review finding", () => {
  const selection: ChatContextSelection = {
    projectId: "p1",
    reviewId: "r1",
    findingId: "f1",
  };
  assert.equal(selection.findingId, "f1");
});

test("ask AI navigation builds query params", () => {
  const projectId = "p1";
  const reviewId = "r1";
  const findingId = "f1";
  const prompt = "Explain this finding and how I should fix it.";
  const href = `/ai-chat?project_id=${encodeURIComponent(projectId)}&review_id=${encodeURIComponent(reviewId)}&finding_id=${encodeURIComponent(findingId)}&prompt=${encodeURIComponent(prompt)}`;
  assert.ok(href.includes("project_id=p1"));
  assert.ok(href.includes("finding_id=f1"));
  assert.ok(href.includes("Explain%20this%20finding"));
});

test("send message response distinguishes AI unavailable", () => {
  const response: ChatSendMessageResponse = {
    user_message: {
      id: "m1",
      conversation_id: "c1",
      role: "USER",
      content: "Explain this finding",
      created_at: new Date().toISOString(),
    },
    assistant_message: {
      id: "m2",
      conversation_id: "c1",
      role: "ASSISTANT",
      content: "AI assistance is currently unavailable.",
      created_at: new Date().toISOString(),
    },
    conversation: {
      id: "c1",
      user_id: "u1",
      project_id: null,
      review_id: null,
      title: "Explain this finding",
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      message_count: 2,
    },
    ai_available: false,
    error: "AI assistance is currently unavailable.",
  };
  assert.equal(response.ai_available, false);
  assert.ok(response.user_message.content.length > 0);
});

test("message roles are constrained", () => {
  const message: ChatMessage = {
    id: "m1",
    conversation_id: "c1",
    role: "ASSISTANT",
    content: "```python\nprint('ok')\n```",
    created_at: new Date().toISOString(),
  };
  assert.equal(message.role, "ASSISTANT");
  assert.ok(message.content.includes("```"));
});
