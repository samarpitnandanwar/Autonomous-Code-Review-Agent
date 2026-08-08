import { apiClient } from "@/lib/api/client";
import type {
  ChatConversation,
  ChatConversationCreateInput,
  ChatConversationDetail,
  ChatMessageCreateInput,
  ChatMessageList,
  ChatSendMessageResponse,
  PaginatedChatConversations,
} from "@/types/chat";

export const chatService = {
  listConversations(params?: {
    project_id?: string;
    page?: number;
    page_size?: number;
  }): Promise<PaginatedChatConversations> {
    const query = new URLSearchParams();
    if (params?.project_id) query.set("project_id", params.project_id);
    if (params?.page) query.set("page", String(params.page));
    if (params?.page_size) query.set("page_size", String(params.page_size));
    const suffix = query.toString() ? `?${query}` : "";
    return apiClient<PaginatedChatConversations>(
      `/api/v1/chat/conversations${suffix}`,
    );
  },

  createConversation(
    payload: ChatConversationCreateInput,
  ): Promise<ChatConversation> {
    return apiClient<ChatConversation>("/api/v1/chat/conversations", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  getConversation(conversationId: string): Promise<ChatConversationDetail> {
    return apiClient<ChatConversationDetail>(
      `/api/v1/chat/conversations/${conversationId}`,
    );
  },

  updateConversation(
    conversationId: string,
    payload: ChatConversationCreateInput,
  ): Promise<ChatConversation> {
    return apiClient<ChatConversation>(
      `/api/v1/chat/conversations/${conversationId}`,
      {
        method: "PATCH",
        body: JSON.stringify(payload),
      },
    );
  },

  deleteConversation(conversationId: string): Promise<void> {
    return apiClient<void>(`/api/v1/chat/conversations/${conversationId}`, {
      method: "DELETE",
    });
  },

  listMessages(conversationId: string): Promise<ChatMessageList> {
    return apiClient<ChatMessageList>(
      `/api/v1/chat/conversations/${conversationId}/messages`,
    );
  },

  sendMessage(
    conversationId: string,
    payload: ChatMessageCreateInput,
  ): Promise<ChatSendMessageResponse> {
    return apiClient<ChatSendMessageResponse>(
      `/api/v1/chat/conversations/${conversationId}/messages`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
    );
  },
};
