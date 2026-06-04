import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'AI Style Assistant',
  description: 'Chat with our AI stylist for personalized fashion advice',
};

export default function ChatLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
