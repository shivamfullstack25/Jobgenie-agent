/**
 * Chat Agent API Client for JobGenie.
 * 
 * Provides comprehensive chat functionality including real-time messaging,
 * conversation history, streaming responses, and error handling.
 */

import { axiosInstance } from "./axiosInstance";
import { ApiResponse, createApiResponse } from "./types";

// Types
export interface ChatMessage {
  message: string;
  conversation_id?: string;
  include_job_insights?: boolean;
  include_activity_history?: boolean;
}

export interface ChatResponse {
  response: string;
  conversation_id: string;
  context_used: Record<string, any>;
  suggestions: string[];
  timestamp: string;
  processing_time: number;
}

export interface ChatHistoryMessage {
  message: string;
  response: string;
  timestamp: string;
  processing_time: number;
}

export interface ChatConversation {
  conversation_id: string;
  messages: ChatHistoryMessage[];
  created_at: string;
  updated_at: string;
  message_count: number;
}

export interface ChatCapabilities {
  features: string[];
  supported_topics: string[];
  ai_models: string[];
  limitations: string[];
}

export interface ChatStats {
  total_conversations: number;
  total_messages: number;
  average_response_time: number;
  most_common_topics: string[];
  last_chat_at?: string;
}

// API Functions
export const chatApi = {
  /**
   * Send a message to the chat agent
   */
  sendMessage: async (messageData: ChatMessage): Promise<ApiResponse<ChatResponse>> => {
    try {
      const response = await axiosInstance.post("/chat/", messageData);
      return createApiResponse(true, response.data);
    } catch (error: any) {
      console.error("Failed to send chat message:", error);
      return createApiResponse(false, null, error.response?.data?.detail || "Failed to send message");
    }
  },

  /**
   * Get chat capabilities and features
   */
  getCapabilities: async (): Promise<ApiResponse<ChatCapabilities>> => {
    try {
      const response = await axiosInstance.get("/chat/capabilities");
      return createApiResponse(true, response.data);
    } catch (error: any) {
      console.error("Failed to get chat capabilities:", error);
      return createApiResponse(false, null, error.response?.data?.detail || "Failed to get capabilities");
    }
  },

  /**
   * Get chat conversation history
   */
  getHistory: async (limit = 10, offset = 0): Promise<ApiResponse<ChatConversation[]>> => {
    try {
      const response = await axiosInstance.get("/chat/history", {
        params: { limit, offset }
      });
      return createApiResponse(true, response.data);
    } catch (error: any) {
      console.error("Failed to get chat history:", error);
      return createApiResponse(false, null, error.response?.data?.detail || "Failed to get history");
    }
  },

  /**
   * Delete a specific conversation
   */
  deleteConversation: async (conversationId: string): Promise<ApiResponse<{ message: string }>> => {
    try {
      const response = await axiosInstance.delete(`/chat/history/${conversationId}`);
      return createApiResponse(true, response.data);
    } catch (error: any) {
      console.error("Failed to delete conversation:", error);
      return createApiResponse(false, null, error.response?.data?.detail || "Failed to delete conversation");
    }
  },

  /**
   * Stream chat response for real-time experience
   */
  streamMessage: async (
    messageData: ChatMessage,
    onToken: (token: string) => void,
    onComplete: (data: any) => void,
    onError: (error: string) => void
  ): Promise<void> => {
    try {
      const response = await fetch(`${axiosInstance.defaults.baseURL}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": axiosInstance.defaults.headers.common["Authorization"] as string,
        },
        body: JSON.stringify(messageData),
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body?.getReader();
      if (!reader) {
        throw new Error("Stream not available");
      }

      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            const data = line.slice(6);
            try {
              const parsed = JSON.parse(data);
              if (parsed.type === "token") {
                onToken(parsed.token);
              } else if (parsed.type === "complete") {
                onComplete(parsed);
              } else if (parsed.type === "error") {
                onError(parsed.error || "Stream error occurred");
              }
            } catch (e) {
              console.warn("Failed to parse streaming data:", data);
            }
          }
        }
      }
    } catch (error: any) {
      console.error("Streaming error:", error);
      onError(error.message || "Streaming failed");
    }
  }
};

// Legacy support - simplified function
export const sendMessageToChatAgent = async (message: string): Promise<string> => {
  const response = await chatApi.sendMessage({ message });
  if (response.success && response.data) {
    return response.data.response;
  }
  throw new Error(response.error || "Failed to get response");
};

// Utility functions
export const formatChatMessage = (text: string): string => {
  // Basic text formatting for chat display
  return text
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/\n/g, '<br/>');
};

export const getChatMessagePreview = (text: string, maxLength = 100): string => {
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + "...";
};

export const generateConversationTitle = (firstMessage: string): string => {
  const preview = getChatMessagePreview(firstMessage, 50);
  return preview || "New Conversation";
};

// Chat session storage utilities
export const storeChatSession = (conversationId: string, data: any): void => {
  try {
    const sessions = getChatSessions();
    sessions[conversationId] = {
      ...data,
      lastActivity: new Date().toISOString()
    };
    localStorage.setItem("jobgenie_chat_sessions", JSON.stringify(sessions));
  } catch (error) {
    console.warn("Failed to store chat session:", error);
  }
};

export const getChatSessions = (): Record<string, any> => {
  try {
    const stored = localStorage.getItem("jobgenie_chat_sessions");
    return stored ? JSON.parse(stored) : {};
  } catch (error) {
    console.warn("Failed to get chat sessions:", error);
    return {};
  }
};

export const clearChatSessions = (): void => {
  try {
    localStorage.removeItem("jobgenie_chat_sessions");
  } catch (error) {
    console.warn("Failed to clear chat sessions:", error);
  }
};

export default chatApi; 