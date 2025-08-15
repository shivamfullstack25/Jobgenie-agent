/**
 * Chat Agent Page for JobGenie.
 * 
 * Provides an intelligent conversational AI interface with real-time messaging,
 * conversation history, typing indicators, and comprehensive chat features.
 */

import React, { useState, useEffect, useRef, useCallback } from "react";
import { Send, MessageCircle, History, Settings, Sparkles, Brain, Clock, Trash2, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import { Label } from "@/components/ui/label";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { toast } from "@/components/ui/use-toast";
import { LoadingSpinner, InlineLoadingSpinner } from "@/components/LoadingSpinner";
import { PageWrapper } from "@/components/PageWrapper";
import { cn } from "@/lib/utils";
import { 
  chatApi, 
  formatChatMessage, 
  generateConversationTitle,
  getChatMessagePreview,
  type ChatResponse,
  type ChatConversation,
  type ChatCapabilities
} from "@/api/chatApi";

// Types
interface Message {
  id: string;
  sender: 'user' | 'agent';
  text: string;
  timestamp: Date;
  processing_time?: number;
  suggestions?: string[];
  isStreaming?: boolean;
}

interface ChatSettings {
  includeJobInsights: boolean;
  includeActivityHistory: boolean;
  enableStreaming: boolean;
}

export const ChatAgent: React.FC = () => {
  // State management
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [streaming, setStreaming] = useState(false);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);
  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [capabilities, setCapabilities] = useState<ChatCapabilities | null>(null);
  const [settings, setSettings] = useState<ChatSettings>({
    includeJobInsights: true,
    includeActivityHistory: true,
    enableStreaming: true
  });
  const [activeTab, setActiveTab] = useState("chat");

  // Refs
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const streamingMessageRef = useRef<string>("");

  // Auto-scroll to bottom
  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // Load initial data
  useEffect(() => {
    loadCapabilities();
    loadConversationHistory();
  }, []);

  // Load chat capabilities
  const loadCapabilities = async () => {
    try {
      const response = await chatApi.getCapabilities();
      if (response.success && response.data) {
        setCapabilities(response.data);
      }
    } catch (error) {
      console.error("Failed to load capabilities:", error);
    }
  };

  // Load conversation history
  const loadConversationHistory = async () => {
    try {
      const response = await chatApi.getHistory(20);
      if (response.success && response.data) {
        setConversations(response.data);
      }
    } catch (error) {
      console.error("Failed to load conversation history:", error);
    }
  };

  // Add message to current conversation
  const addMessage = useCallback((message: Omit<Message, 'id' | 'timestamp'>) => {
    const newMessage: Message = {
      ...message,
      id: Date.now().toString(),
      timestamp: new Date()
    };
    setMessages(prev => [...prev, newMessage]);
    return newMessage;
  }, []);

  // Update streaming message
  const updateStreamingMessage = useCallback((messageId: string, text: string) => {
    setMessages(prev => prev.map(msg => 
      msg.id === messageId 
        ? { ...msg, text, isStreaming: true }
        : msg
    ));
  }, []);

  // Complete streaming message
  const completeStreamingMessage = useCallback((messageId: string, suggestions?: string[]) => {
    setMessages(prev => prev.map(msg => 
      msg.id === messageId 
        ? { ...msg, isStreaming: false, suggestions }
        : msg
    ));
  }, []);

  // Send message with streaming support
  const sendMessage = async () => {
    if (!input.trim() || loading || streaming) return;

    const userMessage = addMessage({
      sender: "user",
      text: input.trim()
    });

    const messageText = input.trim();
    setInput("");
    
    if (settings.enableStreaming) {
      setStreaming(true);
      streamingMessageRef.current = "";
      
      const agentMessage = addMessage({
        sender: "agent",
        text: "",
        isStreaming: true
      });

      try {
        await chatApi.streamMessage(
          {
            message: messageText,
            conversation_id: currentConversationId || undefined,
            include_job_insights: settings.includeJobInsights,
            include_activity_history: settings.includeActivityHistory
          },
          // On token received
          (token: string) => {
            streamingMessageRef.current += token;
            updateStreamingMessage(agentMessage.id, streamingMessageRef.current);
          },
          // On completion
          (data: any) => {
            setCurrentConversationId(data.conversation_id);
            completeStreamingMessage(agentMessage.id, data.suggestions);
            setStreaming(false);
            loadConversationHistory(); // Refresh history
          },
          // On error
          (error: string) => {
            console.error("Streaming error:", error);
            updateStreamingMessage(agentMessage.id, "Sorry, I encountered an error. Please try again.");
            completeStreamingMessage(agentMessage.id);
            setStreaming(false);
            toast({
              title: "Chat Error",
              description: error,
              variant: "destructive"
            });
          }
        );
      } catch (error) {
        console.error("Failed to stream message:", error);
        setStreaming(false);
        toast({
          title: "Chat Error",
          description: "Failed to send message. Please try again.",
          variant: "destructive"
        });
      }
    } else {
      // Regular non-streaming message
      setLoading(true);
      try {
        const response = await chatApi.sendMessage({
          message: messageText,
          conversation_id: currentConversationId || undefined,
          include_job_insights: settings.includeJobInsights,
          include_activity_history: settings.includeActivityHistory
        });

        if (response.success && response.data) {
          const chatResponse = response.data;
          setCurrentConversationId(chatResponse.conversation_id);
          
          addMessage({
            sender: "agent",
            text: chatResponse.response,
            processing_time: chatResponse.processing_time,
            suggestions: chatResponse.suggestions
          });

          loadConversationHistory(); // Refresh history
        } else {
          throw new Error(response.error || "Failed to get response");
        }
      } catch (error: any) {
        console.error("Failed to send message:", error);
        toast({
          title: "Chat Error", 
          description: error.message || "Failed to send message",
          variant: "destructive"
        });
      } finally {
        setLoading(false);
      }
    }
  };

  // Start new conversation
  const startNewConversation = () => {
    setMessages([]);
    setCurrentConversationId(null);
    setActiveTab("chat");
    inputRef.current?.focus();
  };

  // Load existing conversation
  const loadConversation = (conversation: ChatConversation) => {
    const loadedMessages: Message[] = [];
    
    conversation.messages.forEach((msg, index) => {
      loadedMessages.push({
        id: `${conversation.conversation_id}-user-${index}`,
        sender: "user",
        text: msg.message,
        timestamp: new Date(msg.timestamp)
      });
      
      loadedMessages.push({
        id: `${conversation.conversation_id}-agent-${index}`,
        sender: "agent", 
        text: msg.response,
        timestamp: new Date(msg.timestamp),
        processing_time: msg.processing_time
      });
    });

    setMessages(loadedMessages);
    setCurrentConversationId(conversation.conversation_id);
    setActiveTab("chat");
  };

  // Delete conversation
  const deleteConversation = async (conversationId: string) => {
    try {
      const response = await chatApi.deleteConversation(conversationId);
      if (response.success) {
        toast({
          title: "Conversation Deleted",
          description: "Conversation has been successfully deleted."
        });
        loadConversationHistory();
        
        // If current conversation was deleted, start new one
        if (currentConversationId === conversationId) {
          startNewConversation();
        }
      }
    } catch (error) {
      toast({
        title: "Delete Failed",
        description: "Failed to delete conversation",
        variant: "destructive"
      });
    }
  };

  // Handle suggestion click
  const handleSuggestionClick = (suggestion: string) => {
    setInput(suggestion);
    inputRef.current?.focus();
  };

  // Handle key press
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <PageWrapper>
      <div className="container mx-auto px-4 py-6 max-w-7xl">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg">
              <Brain className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
                JobGenie AI Assistant
              </h1>
              <p className="text-gray-600 dark:text-gray-400">
                Get personalized career guidance and job search advice
              </p>
            </div>
          </div>
          
          <div className="flex items-center space-x-2">
            <Button
              variant="outline"
              size="sm"
              onClick={startNewConversation}
              className="flex items-center space-x-2"
            >
              <MessageCircle className="h-4 w-4" />
              <span>New Chat</span>
            </Button>
            
            <Dialog>
              <DialogTrigger asChild>
                <Button variant="outline" size="sm">
                  <Settings className="h-4 w-4" />
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Chat Settings</DialogTitle>
                  <DialogDescription>
                    Customize your chat experience
                  </DialogDescription>
                </DialogHeader>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="job-insights">Include Job Insights</Label>
                    <Switch
                      id="job-insights"
                      checked={settings.includeJobInsights}
                      onCheckedChange={(checked) => 
                        setSettings(prev => ({ ...prev, includeJobInsights: checked }))
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="activity-history">Include Activity History</Label>
                    <Switch
                      id="activity-history"
                      checked={settings.includeActivityHistory}
                      onCheckedChange={(checked) => 
                        setSettings(prev => ({ ...prev, includeActivityHistory: checked }))
                      }
                    />
                  </div>
                  <div className="flex items-center justify-between">
                    <Label htmlFor="streaming">Enable Streaming</Label>
                    <Switch
                      id="streaming"
                      checked={settings.enableStreaming}
                      onCheckedChange={(checked) => 
                        setSettings(prev => ({ ...prev, enableStreaming: checked }))
                      }
                    />
                  </div>
                </div>
              </DialogContent>
            </Dialog>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* Main Chat Area */}
          <div className="lg:col-span-3">
            <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
              <TabsList className="grid w-full grid-cols-2">
                <TabsTrigger value="chat">Chat</TabsTrigger>
                <TabsTrigger value="capabilities">Capabilities</TabsTrigger>
              </TabsList>

              <TabsContent value="chat" className="space-y-4">
                <Card className="h-[600px] flex flex-col">
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-2">
                        <Sparkles className="h-5 w-5 text-blue-500" />
                        <CardTitle className="text-lg">AI Assistant</CardTitle>
                      </div>
                      {currentConversationId && (
                        <Badge variant="outline" className="text-xs">
                          Conversation Active
                        </Badge>
                      )}
                    </div>
                  </CardHeader>
                  
                  {/* Messages Area */}
                  <CardContent className="flex-1 overflow-hidden">
                    <ScrollArea className="h-full pr-4">
                      <div className="space-y-4">
                        {messages.length === 0 ? (
                          <div className="flex flex-col items-center justify-center h-64 text-center">
                            <Brain className="h-12 w-12 text-gray-400 mb-4" />
                            <h3 className="text-lg font-medium text-gray-900 dark:text-white">
                              Welcome to JobGenie AI Assistant
                            </h3>
                            <p className="text-gray-600 dark:text-gray-400 max-w-md">
                              Ask me anything about your career, job search, resume, or professional development.
                              I have access to your profile and can provide personalized guidance.
                            </p>
                            <div className="mt-4 flex flex-wrap gap-2 justify-center">
                              {[
                                "What are my top strengths?",
                                "How can I improve my resume?", 
                                "Show me job search strategies"
                              ].map((suggestion) => (
                                <Button
                                  key={suggestion}
                                  variant="outline"
                                  size="sm"
                                  onClick={() => handleSuggestionClick(suggestion)}
                                  className="text-xs"
                                >
                                  {suggestion}
                                </Button>
                              ))}
                            </div>
                          </div>
                        ) : (
                          <>
                            {messages.map((message) => (
                              <div
                                key={message.id}
                                className={cn(
                                  "flex w-full",
                                  message.sender === "user" ? "justify-end" : "justify-start"
                                )}
                              >
                                <div
                                  className={cn(
                                    "max-w-[80%] rounded-lg px-4 py-2",
                                    message.sender === "user"
                                      ? "bg-blue-500 text-white"
                                      : "bg-gray-100 dark:bg-gray-800 text-gray-900 dark:text-white"
                                  )}
                                >
                                  <div
                                    className="text-sm"
                                    dangerouslySetInnerHTML={{ 
                                      __html: formatChatMessage(message.text) 
                                    }}
                                  />
                                  
                                  {message.isStreaming && (
                                    <div className="flex items-center mt-2">
                                      <InlineLoadingSpinner />
                                      <span className="text-xs ml-2 opacity-70">Thinking...</span>
                                    </div>
                                  )}
                                  
                                  {message.processing_time && (
                                    <div className="flex items-center mt-2 text-xs opacity-70">
                                      <Clock className="h-3 w-3 mr-1" />
                                      {message.processing_time.toFixed(1)}s
                                    </div>
                                  )}
                                  
                                  {message.suggestions && message.suggestions.length > 0 && (
                                    <div className="mt-3 space-y-1">
                                      <p className="text-xs opacity-70">Suggestions:</p>
                                      {message.suggestions.map((suggestion, index) => (
                                        <Button
                                          key={index}
                                          variant="ghost"
                                          size="sm"
                                          className="h-auto p-2 text-xs justify-start bg-white/10 hover:bg-white/20"
                                          onClick={() => handleSuggestionClick(suggestion)}
                                        >
                                          {suggestion}
                                        </Button>
                                      ))}
                                    </div>
                                  )}
                                </div>
                              </div>
                            ))}
                            
                            {(loading || streaming) && (
                              <div className="flex justify-start">
                                <div className="bg-gray-100 dark:bg-gray-800 rounded-lg px-4 py-2 max-w-[80%]">
                                  <div className="flex items-center space-x-2">
                                    <InlineLoadingSpinner />
                                    <span className="text-sm text-gray-600 dark:text-gray-400">
                                      JobGenie is thinking...
                                    </span>
                                  </div>
                                </div>
                              </div>
                            )}
                          </>
                        )}
                        <div ref={messagesEndRef} />
                      </div>
                    </ScrollArea>
                  </CardContent>
                  
                  {/* Input Area */}
                  <div className="border-t p-4">
                    <div className="flex space-x-2">
                      <Input
                        ref={inputRef}
                        placeholder="Ask JobGenie anything about your career..."
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        onKeyPress={handleKeyPress}
                        disabled={loading || streaming}
                        className="flex-1"
                      />
                      <Button
                        onClick={sendMessage}
                        disabled={!input.trim() || loading || streaming}
                        size="sm"
                        className="px-3"
                      >
                        {loading || streaming ? (
                          <InlineLoadingSpinner />
                        ) : (
                          <Send className="h-4 w-4" />
                        )}
                      </Button>
                    </div>
                  </div>
                </Card>
              </TabsContent>

              <TabsContent value="capabilities" className="space-y-4">
                <Card>
                  <CardHeader>
                    <CardTitle>AI Assistant Capabilities</CardTitle>
                    <CardDescription>
                      Learn what your JobGenie AI assistant can help you with
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-6">
                    {capabilities ? (
                      <>
                        <div>
                          <h4 className="font-medium mb-2">Features</h4>
                          <div className="flex flex-wrap gap-2">
                            {capabilities.features.map((feature) => (
                              <Badge key={feature} variant="secondary">
                                {feature}
                              </Badge>
                            ))}
                          </div>
                        </div>
                        
                        <Separator />
                        
                        <div>
                          <h4 className="font-medium mb-2">Supported Topics</h4>
                          <div className="flex flex-wrap gap-2">
                            {capabilities.supported_topics.map((topic) => (
                              <Badge key={topic} variant="outline">
                                {topic}
                              </Badge>
                            ))}
                          </div>
                        </div>
                        
                        <Separator />
                        
                        <div>
                          <h4 className="font-medium mb-2">AI Models</h4>
                          <div className="flex flex-wrap gap-2">
                            {capabilities.ai_models.map((model) => (
                              <Badge key={model} variant="default">
                                {model}
                              </Badge>
                            ))}
                          </div>
                        </div>
                        
                        {capabilities.limitations.length > 0 && (
                          <>
                            <Separator />
                            <div>
                              <h4 className="font-medium mb-2">Limitations</h4>
                              <ul className="text-sm text-gray-600 dark:text-gray-400 space-y-1">
                                {capabilities.limitations.map((limitation, index) => (
                                  <li key={index}>• {limitation}</li>
                                ))}
                              </ul>
                            </div>
                          </>
                        )}
                      </>
                    ) : (
                      <div className="flex items-center justify-center py-8">
                        <LoadingSpinner />
                      </div>
                    )}
                  </CardContent>
                </Card>
              </TabsContent>
            </Tabs>
          </div>

          {/* Sidebar - Conversation History */}
          <div className="space-y-4">
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">Recent Conversations</CardTitle>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={loadConversationHistory}
                  >
                    <RefreshCw className="h-4 w-4" />
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-64">
                  {conversations.length > 0 ? (
                    <div className="space-y-2">
                      {conversations.map((conversation) => {
                        const title = conversation.messages.length > 0 
                          ? generateConversationTitle(conversation.messages[0].message)
                          : "Empty Conversation";
                        
                        return (
                          <div
                            key={conversation.conversation_id}
                            className={cn(
                              "p-3 rounded-lg border cursor-pointer hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors",
                              currentConversationId === conversation.conversation_id
                                ? "bg-blue-50 dark:bg-blue-900/20 border-blue-200 dark:border-blue-800"
                                : "border-gray-200 dark:border-gray-700"
                            )}
                            onClick={() => loadConversation(conversation)}
                          >
                            <div className="flex items-start justify-between">
                              <div className="flex-1 min-w-0">
                                <p className="text-sm font-medium truncate">
                                  {title}
                                </p>
                                <p className="text-xs text-gray-500 dark:text-gray-400">
                                  {conversation.message_count} messages
                                </p>
                                <p className="text-xs text-gray-400 dark:text-gray-500">
                                  {new Date(conversation.updated_at).toLocaleDateString()}
                                </p>
                              </div>
                              <Button
                                variant="ghost"
                                size="sm"
                                className="h-auto p-1"
                                onClick={(e) => {
                                  e.stopPropagation();
                                  deleteConversation(conversation.conversation_id);
                                }}
                              >
                                <Trash2 className="h-3 w-3" />
                              </Button>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="text-center py-8 text-gray-500 dark:text-gray-400">
                      <History className="h-8 w-8 mx-auto mb-2 opacity-50" />
                      <p className="text-sm">No conversations yet</p>
                      <p className="text-xs">Start chatting to see history</p>
                    </div>
                  )}
                </ScrollArea>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </PageWrapper>
  );
}; 