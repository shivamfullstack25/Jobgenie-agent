/**
 * Chat Demo Component - Simple demonstration of chat functionality.
 */

import React, { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Brain, Send, MessageCircle, Sparkles } from "lucide-react";
import { chatApi } from "@/api/chatApi";
import { toast } from "@/components/ui/use-toast";
import { InlineLoadingSpinner } from "@/components/LoadingSpinner";

interface DemoMessage {
  id: string;
  sender: 'user' | 'agent';
  text: string;
  timestamp: Date;
  suggestions?: string[];
}

export const ChatDemo: React.FC = () => {
  const [messages, setMessages] = useState<DemoMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);

  const addMessage = (message: Omit<DemoMessage, 'id' | 'timestamp'>) => {
    const newMessage: DemoMessage = {
      ...message,
      id: Date.now().toString(),
      timestamp: new Date()
    };
    setMessages(prev => [...prev, newMessage]);
    return newMessage;
  };

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMessage = addMessage({
      sender: "user",
      text: input.trim()
    });

    const messageText = input.trim();
    setInput("");
    setLoading(true);

    try {
      const response = await chatApi.sendMessage({
        message: messageText,
        include_job_insights: true,
        include_activity_history: true
      });

      if (response.success && response.data) {
        addMessage({
          sender: "agent",
          text: response.data.response,
          suggestions: response.data.suggestions
        });
      } else {
        throw new Error(response.error || "Failed to get response");
      }
    } catch (error: any) {
      console.error("Chat error:", error);
      addMessage({
        sender: "agent",
        text: "Sorry, I encountered an error. Please try again later."
      });
      toast({
        title: "Chat Error",
        description: error.message || "Failed to send message",
        variant: "destructive"
      });
    } finally {
      setLoading(false);
    }
  };

  const handleSuggestionClick = (suggestion: string) => {
    setInput(suggestion);
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <Card className="w-full max-w-2xl mx-auto">
      <CardHeader className="pb-3">
        <div className="flex items-center space-x-2">
          <div className="p-2 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg">
            <Brain className="h-5 w-5 text-white" />
          </div>
          <CardTitle>JobGenie Chat Demo</CardTitle>
          <Badge variant="secondary">AI Assistant</Badge>
        </div>
      </CardHeader>
      
      <CardContent className="space-y-4">
        {/* Messages Area */}
        <div className="h-64 overflow-y-auto border rounded-lg p-3 bg-gray-50 dark:bg-gray-900">
          {messages.length === 0 ? (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <Sparkles className="h-8 w-8 text-gray-400 mb-2" />
              <p className="text-gray-600 dark:text-gray-400 text-sm">
                Start a conversation with your AI career assistant
              </p>
              <div className="mt-3 flex flex-wrap gap-2 justify-center">
                {[
                  "What are my strengths?",
                  "How can I improve my resume?",
                  "Give me job search tips"
                ].map((suggestion) => (
                  <Button
                    key={suggestion}
                    variant="outline"
                    size="sm"
                    className="text-xs"
                    onClick={() => handleSuggestionClick(suggestion)}
                  >
                    {suggestion}
                  </Button>
                ))}
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              {messages.map((message) => (
                <div
                  key={message.id}
                  className={`flex ${message.sender === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[80%] rounded-lg px-3 py-2 ${
                      message.sender === "user"
                        ? "bg-blue-500 text-white"
                        : "bg-white dark:bg-gray-800 border text-gray-900 dark:text-white"
                    }`}
                  >
                    <p className="text-sm">{message.text}</p>
                    
                    {message.suggestions && message.suggestions.length > 0 && (
                      <div className="mt-2 space-y-1">
                        <p className="text-xs opacity-70">Try asking:</p>
                        {message.suggestions.slice(0, 2).map((suggestion, index) => (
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
              
              {loading && (
                <div className="flex justify-start">
                  <div className="bg-white dark:bg-gray-800 border rounded-lg px-3 py-2 max-w-[80%]">
                    <div className="flex items-center space-x-2">
                      <InlineLoadingSpinner />
                      <span className="text-sm text-gray-600 dark:text-gray-400">
                        Thinking...
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
        
        {/* Input Area */}
        <div className="flex space-x-2">
          <Input
            placeholder="Ask your AI career assistant..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyPress={handleKeyPress}
            disabled={loading}
            className="flex-1"
          />
          <Button
            onClick={sendMessage}
            disabled={!input.trim() || loading}
            size="sm"
            className="px-3"
          >
            {loading ? (
              <InlineLoadingSpinner />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </div>
        
        <div className="flex items-center justify-center space-x-2 text-xs text-gray-500 dark:text-gray-400">
          <MessageCircle className="h-3 w-3" />
          <span>Powered by JobGenie AI - Get personalized career guidance</span>
        </div>
      </CardContent>
    </Card>
  );
}; 