export type ChatMessageRole = "USER" | "ASSISTANT" | "SYSTEM";

export interface ChatConversation {
  id: string;
  user_id: string;
  project_id: string | null;
  review_id: string | null;
  finding_id?: string | null;
  title: string;
  project_name?: string | null;
  review_branch?: string | null;
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: ChatMessageRole;
  content: string;
  created_at: string;
}

export interface ChatConversationDetail extends ChatConversation {
  messages: ChatMessage[];
}

export interface PaginatedChatConversations {
  items: ChatConversation[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ChatMessageList {
  items: ChatMessage[];
  total: number;
}

export interface ChatContextSelection {
  projectId: string | null;
  reviewId: string | null;
  findingId: string | null;
}

export interface ChatConversationCreateInput {
  title?: string;
  project_id?: string | null;
  review_id?: string | null;
  finding_id?: string | null;
}

export interface ChatMessageCreateInput {
  content: string;
  finding_id?: string | null;
}

export interface ChatSendMessageResponse {
  user_message: ChatMessage;
  assistant_message: ChatMessage | null;
  conversation: ChatConversation;
  ai_available: boolean;
  error: string | null;
}
