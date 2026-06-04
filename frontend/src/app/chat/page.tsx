'use client';

import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Send,
  Sparkles,
  Image as ImageIcon,
  Mic,
  MoreVertical,
  ThumbsUp,
  ThumbsDown,
  Copy,
  RotateCcw,
  ShoppingBag,
  Heart,
  Camera,
  X,
} from 'lucide-react';
import { cn } from '@/lib/utils';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  products?: Array<{
    id: number;
    name: string;
    price: number;
    image?: string;
  }>;
  actions?: string[];
}

const initialMessages: Message[] = [
  {
    id: '1',
    role: 'assistant',
    content: "Hi! 👋 I'm your AI Style Assistant. I can help you find the perfect outfit, give styling advice, or help you explore our collection. What are you looking for today?",
    timestamp: new Date(),
    actions: ['Browse New Arrivals', 'Get Outfit Ideas', 'Find Similar Items'],
  },
];

const suggestionChips = [
  'Show me summer dresses',
  'What goes well with jeans?',
  'I need an outfit for a wedding',
  'Help me build a capsule wardrobe',
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>(initialMessages);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const sendMessage = async (content: string) => {
    if (!content.trim()) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: 'user',
      content,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsTyping(true);

    // Simulate AI response
    await new Promise((resolve) => setTimeout(resolve, 1500));

    const assistantMessage: Message = {
      id: (Date.now() + 1).toString(),
      role: 'assistant',
      content: getAIResponse(content),
      timestamp: new Date(),
      products: content.toLowerCase().includes('dress')
        ? [
            { id: 1, name: 'Floral Maxi Dress', price: 89.99 },
            { id: 2, name: 'Elegant Evening Gown', price: 159.99 },
            { id: 3, name: 'Casual Summer Dress', price: 69.99 },
          ]
        : undefined,
      actions: ['Show More', 'Try On', 'Save for Later'],
    };

    setMessages((prev) => [...prev, assistantMessage]);
    setIsTyping(false);
  };

  const getAIResponse = (input: string): string => {
    const lowerInput = input.toLowerCase();
    
    if (lowerInput.includes('dress')) {
      return "Great choice! I found some beautiful dresses for you. Here are my top picks based on current trends and your style profile. Each one can be virtually tried on to see how it looks on you! 👗";
    }
    if (lowerInput.includes('jeans')) {
      return "Jeans are so versatile! Here are some great pairing ideas:\n\n• **Casual**: A white t-shirt and sneakers\n• **Smart Casual**: A blazer and loafers\n• **Date Night**: A silk blouse and heels\n\nWould you like me to show you specific items for any of these looks?";
    }
    if (lowerInput.includes('wedding')) {
      return "How exciting! 💍 For a wedding, I'd recommend:\n\n• A formal cocktail dress for evening events\n• A midi dress with florals for garden weddings\n• A tailored jumpsuit for a modern look\n\nWhat's the wedding's dress code and season?";
    }
    return "I'd be happy to help you with that! Could you tell me more about what you're looking for? Are you shopping for a specific occasion, or would you like me to suggest some trending styles?";
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950 flex">
      {/* Sidebar */}
      <div className="hidden lg:flex w-80 flex-col border-r border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
        <div className="p-4 border-b border-gray-200 dark:border-gray-800">
          <h2 className="font-display font-bold text-lg text-gray-900 dark:text-white">
            Conversations
          </h2>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-2">
          {/* Current Conversation */}
          <div className="p-3 bg-primary-50 dark:bg-primary-900/20 rounded-lg border border-primary-200 dark:border-primary-800">
            <div className="flex items-start gap-3">
              <div className="w-10 h-10 rounded-full bg-primary-100 dark:bg-primary-800 flex items-center justify-center">
                <Sparkles className="h-5 w-5 text-primary-600 dark:text-primary-400" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-gray-900 dark:text-white truncate">
                  New Style Session
                </p>
                <p className="text-sm text-gray-500 truncate">Just now</p>
              </div>
            </div>
          </div>

          {/* Past Conversations */}
          {[
            { title: 'Summer Outfit Ideas', date: 'Yesterday' },
            { title: 'Wedding Guest Dress', date: '3 days ago' },
            { title: 'Capsule Wardrobe', date: 'Last week' },
          ].map((convo, i) => (
            <button
              key={i}
              className="w-full p-3 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 text-left transition-colors"
            >
              <p className="font-medium text-gray-900 dark:text-white truncate">
                {convo.title}
              </p>
              <p className="text-sm text-gray-500 truncate">{convo.date}</p>
            </button>
          ))}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Chat Header */}
        <div className="bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800 px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-500 to-secondary-500 flex items-center justify-center">
                <Sparkles className="h-5 w-5 text-white" />
              </div>
              <div>
                <h1 className="font-display font-bold text-gray-900 dark:text-white">
                  AI Style Assistant
                </h1>
                <p className="text-sm text-green-600 flex items-center gap-1">
                  <span className="w-2 h-2 bg-green-500 rounded-full" />
                  Online
                </p>
              </div>
            </div>
            <button className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg">
              <MoreVertical className="h-5 w-5 text-gray-500" />
            </button>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          <AnimatePresence initial={false}>
            {messages.map((message) => (
              <motion.div
                key={message.id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className={cn(
                  'flex gap-4',
                  message.role === 'user' ? 'flex-row-reverse' : ''
                )}
              >
                {/* Avatar */}
                <div
                  className={cn(
                    'w-10 h-10 rounded-full flex-shrink-0 flex items-center justify-center',
                    message.role === 'assistant'
                      ? 'bg-gradient-to-br from-primary-500 to-secondary-500'
                      : 'bg-gray-300 dark:bg-gray-700'
                  )}
                >
                  {message.role === 'assistant' ? (
                    <Sparkles className="h-5 w-5 text-white" />
                  ) : (
                    <span className="text-lg">👤</span>
                  )}
                </div>

                {/* Message Content */}
                <div
                  className={cn(
                    'max-w-2xl',
                    message.role === 'user' ? 'text-right' : ''
                  )}
                >
                  <div
                    className={cn(
                      'rounded-2xl px-4 py-3 inline-block text-left',
                      message.role === 'assistant'
                        ? 'bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800'
                        : 'bg-primary-600 text-white'
                    )}
                  >
                    <p className="whitespace-pre-wrap">{message.content}</p>
                  </div>

                  {/* Products */}
                  {message.products && (
                    <div className="mt-4 grid grid-cols-3 gap-3">
                      {message.products.map((product) => (
                        <div
                          key={product.id}
                          className="bg-white dark:bg-gray-900 rounded-xl border border-gray-200 dark:border-gray-800 p-3 hover:shadow-md transition-shadow"
                        >
                          <div className="aspect-square rounded-lg bg-gray-100 dark:bg-gray-800 mb-2 flex items-center justify-center text-3xl">
                            👗
                          </div>
                          <p className="font-medium text-sm text-gray-900 dark:text-white truncate">
                            {product.name}
                          </p>
                          <p className="text-primary-600 text-sm font-semibold">
                            ${product.price}
                          </p>
                          <div className="mt-2 flex gap-1">
                            <button className="flex-1 btn-sm btn-primary text-xs">
                              <Camera className="h-3 w-3 mr-1" />
                              Try On
                            </button>
                            <button className="p-1.5 border rounded-lg hover:bg-gray-50">
                              <Heart className="h-3 w-3" />
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Actions */}
                  {message.actions && message.role === 'assistant' && (
                    <div className="mt-3 flex flex-wrap gap-2">
                      {message.actions.map((action) => (
                        <button
                          key={action}
                          onClick={() => sendMessage(action)}
                          className="px-3 py-1.5 text-sm border border-gray-300 dark:border-gray-700 rounded-full hover:border-primary-500 hover:text-primary-600 transition-colors"
                        >
                          {action}
                        </button>
                      ))}
                    </div>
                  )}

                  {/* Feedback for assistant messages */}
                  {message.role === 'assistant' && (
                    <div className="mt-2 flex items-center gap-2 text-gray-400">
                      <button className="p-1 hover:text-green-500 transition-colors">
                        <ThumbsUp className="h-4 w-4" />
                      </button>
                      <button className="p-1 hover:text-red-500 transition-colors">
                        <ThumbsDown className="h-4 w-4" />
                      </button>
                      <button className="p-1 hover:text-gray-600 transition-colors">
                        <Copy className="h-4 w-4" />
                      </button>
                    </div>
                  )}
                </div>
              </motion.div>
            ))}
          </AnimatePresence>

          {/* Typing Indicator */}
          {isTyping && (
            <motion.div
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex gap-4"
            >
              <div className="w-10 h-10 rounded-full bg-gradient-to-br from-primary-500 to-secondary-500 flex items-center justify-center">
                <Sparkles className="h-5 w-5 text-white" />
              </div>
              <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl px-4 py-3">
                <div className="flex gap-1">
                  <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" />
                  <span
                    className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                    style={{ animationDelay: '0.1s' }}
                  />
                  <span
                    className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                    style={{ animationDelay: '0.2s' }}
                  />
                </div>
              </div>
            </motion.div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Suggestion Chips */}
        {messages.length === 1 && (
          <div className="px-6 py-3 border-t border-gray-200 dark:border-gray-800">
            <div className="flex flex-wrap gap-2">
              {suggestionChips.map((chip) => (
                <button
                  key={chip}
                  onClick={() => sendMessage(chip)}
                  className="px-4 py-2 bg-gray-100 dark:bg-gray-800 rounded-full text-sm hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors"
                >
                  {chip}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Input Area */}
        <div className="bg-white dark:bg-gray-900 border-t border-gray-200 dark:border-gray-800 p-4">
          <form onSubmit={handleSubmit} className="flex items-end gap-4">
            <div className="flex-1 relative">
              <textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask me anything about fashion..."
                rows={1}
                className="w-full input resize-none pr-24"
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && !e.shiftKey) {
                    e.preventDefault();
                    handleSubmit(e);
                  }
                }}
              />
              <div className="absolute right-2 bottom-2 flex items-center gap-1">
                <button
                  type="button"
                  className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg"
                >
                  <ImageIcon className="h-5 w-5 text-gray-400" />
                </button>
                <button
                  type="button"
                  className="p-2 hover:bg-gray-100 dark:hover:bg-gray-800 rounded-lg"
                >
                  <Mic className="h-5 w-5 text-gray-400" />
                </button>
              </div>
            </div>
            <button
              type="submit"
              disabled={!input.trim()}
              className="btn-primary p-3 rounded-xl disabled:opacity-50"
            >
              <Send className="h-5 w-5" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
