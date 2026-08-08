"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { ChatEmptyState } from "@/components/chat/chat-empty-state";
import { ChatErrorState } from "@/components/chat/chat-error-state";
import { ChatInput } from "@/components/chat/chat-input";
import { ChatMessageList } from "@/components/chat/chat-message-list";
import { ContextSelector } from "@/components/chat/context-selector";
import { ConversationList } from "@/components/chat/conversation-list";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { typography } from "@/lib/constants/design-tokens";
import { ApiError } from "@/lib/api/config";
import { useAuth } from "@/hooks/use-auth";
import { chatService } from "@/services/chat";
import { projectService } from "@/services/projects";
import { reviewService } from "@/services/reviews";
import type {
  ChatContextSelection,
  ChatConversation,
  ChatMessage,
} from "@/types/chat";
import type { Project, Review, ReviewFinding } from "@/types/platform";

export function ChatLayout() {
  const { isAuthenticated, isInitialized } = useAuth();
  const router = useRouter();
  const searchParams = useSearchParams();

  const [projects, setProjects] = useState<Project[]>([]);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [findings, setFindings] = useState<ReviewFinding[]>([]);
  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [context, setContext] = useState<ChatContextSelection>({
    projectId: searchParams.get("project_id"),
    reviewId: searchParams.get("review_id"),
    findingId: searchParams.get("finding_id"),
  });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);
  const [sending, setSending] = useState(false);
  const [bootstrapped, setBootstrapped] = useState(false);

  const loadMeta = useCallback(async () => {
    const [projectPage, reviewPage] = await Promise.all([
      projectService.list({ page: 1, page_size: 50 }),
      reviewService.listRecent({ page: 1, page_size: 50 }),
    ]);
    setProjects(projectPage.items);
    setReviews(reviewPage.items);

    const reviewId = searchParams.get("review_id") || context.reviewId;
    if (reviewId) {
      try {
        const detail = await reviewService.get(reviewId);
        setFindings(detail.findings);
      } catch {
        setFindings([]);
      }
    }
  }, [context.reviewId, searchParams]);

  const loadConversations = useCallback(async () => {
    const page = await chatService.listConversations({ page: 1, page_size: 50 });
    setConversations(page.items);
    return page.items;
  }, []);

  const openConversation = useCallback(async (id: string) => {
    const detail = await chatService.getConversation(id);
    setActiveId(detail.id);
    setMessages(detail.messages);
    setContext({
      projectId: detail.project_id,
      reviewId: detail.review_id,
      findingId: detail.finding_id ?? null,
    });
    if (detail.review_id) {
      try {
        const review = await reviewService.get(detail.review_id);
        setFindings(review.findings);
      } catch {
        /* ignore */
      }
    }
  }, []);

  useEffect(() => {
    if (!(isInitialized && isAuthenticated)) return;
    let cancelled = false;
    void (async () => {
      setLoading(true);
      setError(null);
      try {
        await loadMeta();
        const items = await loadConversations();
        if (cancelled) return;

        const qProject = searchParams.get("project_id");
        const qReview = searchParams.get("review_id");
        const qFinding = searchParams.get("finding_id");
        const prompt = searchParams.get("prompt");

        if (!bootstrapped && (qProject || qReview || qFinding)) {
          setBootstrapped(true);
          setCreating(true);
          try {
            const created = await chatService.createConversation({
              project_id: qProject,
              review_id: qReview,
              finding_id: qFinding,
            });
            await loadConversations();
            await openConversation(created.id);
            if (prompt) {
              setSending(true);
              const result = await chatService.sendMessage(created.id, {
                content: prompt,
                finding_id: qFinding,
              });
              setMessages([
                result.user_message,
                ...(result.assistant_message ? [result.assistant_message] : []),
              ]);
              setConversations((prev) =>
                prev.map((item) =>
                  item.id === created.id ? result.conversation : item,
                ),
              );
              if (!result.ai_available) {
                toast.error(result.error || "AI assistance is currently unavailable.");
              }
            }
            router.replace("/ai-chat");
          } finally {
            setCreating(false);
            setSending(false);
          }
        } else if (items[0] && !activeId) {
          await openConversation(items[0].id);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Unable to load chat.");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isInitialized, isAuthenticated]);

  useEffect(() => {
    let cancelled = false;

    async function loadFindingsForReview() {
      if (!context.reviewId) {
        if (!cancelled) setFindings([]);
        return;
      }
      try {
        const detail = await reviewService.get(context.reviewId);
        if (!cancelled) setFindings(detail.findings);
      } catch {
        if (!cancelled) setFindings([]);
      }
    }

    void loadFindingsForReview();
    return () => {
      cancelled = true;
    };
  }, [context.reviewId]);

  const projectOptions = useMemo(
    () => projects.map((item) => ({ id: item.id, name: item.name })),
    [projects],
  );
  const reviewOptions = useMemo(
    () =>
      reviews.map((item) => ({
        id: item.id,
        project_id: item.project_id,
        label: `${item.project_name} · ${item.status} · ${item.branch}`,
      })),
    [reviews],
  );
  const findingOptions = useMemo(
    () =>
      findings.map((item) => ({
        id: item.id,
        review_id: item.review_id || context.reviewId || "",
        label: `${item.severity} · ${item.title}`,
      })),
    [findings, context.reviewId],
  );

  async function handleCreate() {
    setCreating(true);
    try {
      const created = await chatService.createConversation({
        project_id: context.projectId,
        review_id: context.reviewId,
        finding_id: context.findingId,
      });
      await loadConversations();
      await openConversation(created.id);
      toast.success("Conversation created");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Unable to create chat.");
    } finally {
      setCreating(false);
    }
  }

  async function handleDelete(id: string) {
    try {
      await chatService.deleteConversation(id);
      const items = await loadConversations();
      if (activeId === id) {
        setActiveId(null);
        setMessages([]);
        if (items[0]) await openConversation(items[0].id);
      }
      toast.success("Conversation deleted");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Unable to delete chat.");
    }
  }

  async function handleContextChange(next: ChatContextSelection) {
    setContext(next);
    if (!activeId) return;
    try {
      const updated = await chatService.updateConversation(activeId, {
        project_id: next.projectId,
        review_id: next.reviewId,
        finding_id: next.findingId,
      });
      setConversations((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item)),
      );
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Unable to update context.");
    }
  }

  async function handleSend(content: string) {
    let conversationId = activeId;
    if (!conversationId) {
      setCreating(true);
      try {
        const created = await chatService.createConversation({
          project_id: context.projectId,
          review_id: context.reviewId,
          finding_id: context.findingId,
        });
        conversationId = created.id;
        await loadConversations();
        setActiveId(created.id);
      } catch (err) {
        toast.error(err instanceof ApiError ? err.message : "Unable to create chat.");
        setCreating(false);
        return;
      } finally {
        setCreating(false);
      }
    }

    setSending(true);
    const optimisticId = `tmp-${Date.now()}`;
    setMessages((prev) => [
      ...prev,
      {
        id: optimisticId,
        conversation_id: conversationId!,
        role: "USER",
        content,
        created_at: new Date().toISOString(),
      },
    ]);
    try {
      const result = await chatService.sendMessage(conversationId!, {
        content,
        finding_id: context.findingId,
      });
      setMessages((prev) => {
        const withoutOptimistic = prev.filter((item) => item.id !== optimisticId);
        return [
          ...withoutOptimistic,
          result.user_message,
          ...(result.assistant_message ? [result.assistant_message] : []),
        ];
      });
      setConversations((prev) =>
        prev.map((item) =>
          item.id === result.conversation.id ? result.conversation : item,
        ),
      );
      if (!result.ai_available) {
        toast.error(result.error || "AI assistance is currently unavailable.");
      }
    } catch (err) {
      setMessages((prev) => prev.filter((item) => item.id !== optimisticId));
      toast.error(err instanceof ApiError ? err.message : "Unable to send message.");
    } finally {
      setSending(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-8 w-64" />
        <Skeleton className="h-[32rem] w-full" />
      </div>
    );
  }

  if (error) {
    return (
      <ChatErrorState
        message={error}
        onRetry={() => {
          setLoading(true);
          setError(null);
          void loadConversations()
            .then(() => setLoading(false))
            .catch((err) => {
              setError(err instanceof ApiError ? err.message : "Unable to load chat.");
              setLoading(false);
            });
        }}
      />
    );
  }

  return (
    <div className="space-y-4">
      <div>
        <h1 className={typography.pageTitle}>CodeGuardian AI Assistant</h1>
        <p className="mt-1 text-sm text-muted">
          Project-aware answers grounded in your reviews and findings.
        </p>
      </div>

      <div className="grid gap-4 lg:grid-cols-[280px_minmax(0,1fr)]">
        <div className="rounded-lg border border-border bg-surface p-3">
          <ConversationList
            conversations={conversations}
            activeId={activeId}
            onSelect={(id) => void openConversation(id)}
            onCreate={() => void handleCreate()}
            onDelete={(id) => void handleDelete(id)}
            creating={creating}
            className="h-[34rem]"
          />
        </div>

        <div className="flex min-h-[34rem] flex-col gap-4 rounded-lg border border-border bg-surface p-4">
          <ContextSelector
            projects={projectOptions}
            reviews={reviewOptions}
            findings={findingOptions}
            value={context}
            onChange={(next) => void handleContextChange(next)}
            disabled={sending}
          />

          <div className="min-h-0 flex-1">
            {messages.length === 0 && !sending ? (
              <ChatEmptyState />
            ) : (
              <ChatMessageList
                messages={messages}
                thinking={sending}
                className="h-[22rem]"
              />
            )}
          </div>

          <div className="space-y-2">
            {!sending ? null : (
              <p className="text-xs text-muted">Sending…</p>
            )}
            <ChatInput
              onSend={handleSend}
              sending={sending}
              disabled={creating}
            />
            <div className="flex justify-end">
              <Button
                type="button"
                size="sm"
                variant="ghost"
                disabled={sending || !activeId}
                onClick={() => activeId && void openConversation(activeId)}
              >
                Refresh
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
