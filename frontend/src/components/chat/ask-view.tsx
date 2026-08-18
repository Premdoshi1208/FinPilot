"use client";

import { useState } from "react";
import { PageHeader } from "@/components/layout/page-header";
import { ChatComposer } from "@/components/chat/chat-composer";
import { ChatThread } from "@/components/chat/chat-thread";
import { endpoints, toApiError, type ChatMessage } from "@/lib/api";
import { useDataStatusContext } from "@/components/providers/data-status-provider";

export function AskView() {
  const { data: dataStatus } = useDataStatusContext();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const aiConfigured = dataStatus?.aiAvailable !== false;

  async function send(text: string) {
    const trimmed = text.trim();
    if (!trimmed || sending) return;

    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
      createdAt: new Date().toISOString(),
    };

    setMessages((current) => [...current, userMessage]);
    setDraft("");
    setSending(true);

    try {
      const response = await endpoints.chat({
        message: trimmed,
        conversationId,
      });
      setConversationId(response.conversationId);
      setMessages((current) => [...current, response.message]);
    } catch (reason) {
      const error = toApiError(reason);
      const systemMessage: ChatMessage = {
        id: `system-${Date.now()}`,
        role: "system",
        content: error.isAiUnavailable
          ? error.message.includes("busy")
            ? "FinPilot's AI service is temporarily busy. Your financial data is safe. Please try again in a moment."
            : "AI configuration required. Add GROQ_API_KEY to the backend environment and restart the API. Deterministic financial data remains available on Overview, Transactions, and Analytics."
          : error.isUnreachable
            ? "Unable to reach FinPilot API. Connect the financial intelligence service to get answers grounded in your data."
            : error.message,
        createdAt: new Date().toISOString(),
      };
      setMessages((current) => [...current, systemMessage]);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="mx-auto flex h-full min-h-0 w-full max-w-[1440px] flex-1 flex-col px-4 py-5 sm:px-6 lg:px-8 lg:py-7">
      <PageHeader
        title="Ask FinPilot"
        description="Ask questions grounded in your imported activity. Answers are financial intelligence, not regulated advice."
      />
      {!aiConfigured ? (
        <div className="mt-4 rounded-md border border-border bg-elevated px-4 py-3 text-[13px] text-secondary">
          AI configuration required. Add GROQ_API_KEY to backend/.env and restart the API to enable Ask FinPilot.
        </div>
      ) : null}
      <div className="mt-4 flex min-h-0 flex-1 flex-col overflow-hidden rounded-lg border border-border bg-card shadow-xs">
        <ChatThread
          messages={messages}
          sending={sending}
          onSuggestion={(question) => {
            setDraft(question);
            void send(question);
          }}
        />
        <ChatComposer
          value={draft}
          onChange={setDraft}
          onSubmit={() => void send(draft)}
          disabled={sending}
        />
      </div>
    </div>
  );
}
