import type { ReactNode } from "react";

function inline(text: string): ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}

export function SafeMarkdown({ content }: { content: string }) {
  const blocks = content.trim().split(/\n{2,}/);

  return (
    <div className="space-y-2.5 text-[13px] leading-relaxed text-foreground">
      {blocks.map((block, index) => {
        const lines = block.split("\n");
        if (lines.every((line) => /^\s*[-*]\s+/.test(line) || /^\s*\d+\.\s+/.test(line))) {
          const ordered = lines.some((line) => /^\s*\d+\.\s+/.test(line));
          const List = ordered ? "ol" : "ul";
          return (
            <List
              key={index}
              className={ordered ? "list-decimal space-y-1 pl-5" : "list-disc space-y-1 pl-5"}
            >
              {lines.map((line, lineIndex) => (
                <li key={lineIndex}>{inline(line.replace(/^\s*(?:[-*]|\d+\.)\s+/, ""))}</li>
              ))}
            </List>
          );
        }
        if (/^#{1,3}\s+/.test(lines[0])) {
          const text = lines.join(" ").replace(/^#{1,3}\s+/, "");
          return (
            <p key={index} className="font-semibold tracking-tight">
              {inline(text)}
            </p>
          );
        }
        return <p key={index}>{inline(lines.join(" "))}</p>;
      })}
    </div>
  );
}
