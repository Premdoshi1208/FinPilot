"use client";

import { useEffect, useRef } from "react";
import { ScanSearch } from "lucide-react";
import { EmptyState } from "@/components/ui/empty-state";
import { MessageBubble } from "@/components/chat/message-bubble";
import { StreamingIndicator } from "@/components/chat/streaming-indicator";
import { CHAT_SUGGESTIONS } from "@/lib/constants";
import type { ChatMessage } from "@/lib/api";

export function ChatThread({
  messages,
  sending,
  onSuggestion,
}: {
  messages: ChatMessage[];
  sending: boolean;
  onSuggestion: (question: string) => void;
}) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages, sending]);

  if (messages.length === 0) {
    return (
      <div className="flex flex-1 flex-col overflow-y-auto px-5 py-8">
        <EmptyState
          icon={<ScanSearch className="size-4 text-secondary" strokeWidth={1.75} />}
          title="Financial answers grounded in your data"
          description="Ask about spending, cash flow, subscriptions, health, or affordability. Conversational messages stay short; financial questions stay grounded."
        />
        <ul className="mx-auto mt-2 grid w-full max-w-2xl grid-cols-1 gap-2 sm:grid-cols-2">
          {CHAT_SUGGESTIONS.map((question) => (
            <li key={question}>
              <button
                type="button"
                onClick={() => onSuggestion(question)}
                className="w-full rounded-md border border-border bg-elevated px-3 py-3 text-left text-[13px] text-secondary transition-colors hover:border-strong hover:bg-card-hover hover:text-foreground"
              >
                {question}
              </button>
            </li>
          ))}
        </ul>
      </div>
    );
  }

  const last = messages[messages.length - 1];

  return (
    <div className="flex flex-1 flex-col gap-4 overflow-y-auto px-5 py-5">
      {messages.map((message, index) => (
        <MessageBubble
          key={message.id}
          message={message}
          onFollowUp={
            !sending && index === messages.length - 1 && message.role === "assistant"
              ? onSuggestion
              : undefined
          }
        />
      ))}
      {sending ? (
        <div className="flex items-center gap-2 text-[12px] text-muted">
          <StreamingIndicator />
          Thinking…
        </div>
      ) : null}
      {!sending && last.role === "system" ? (
        <button
          type="button"
          className="self-start text-[12px] font-medium text-accent hover:underline"
          onClick={() => {
            const previous = [...messages].reverse().find((item) => item.role === "user");
            if (previous) onSuggestion(previous.content);
          }}
        >
          Retry
        </button>
      ) : null}
      <div ref={bottomRef} />
    </div>
  );
}
