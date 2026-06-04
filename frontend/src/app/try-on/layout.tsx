import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Virtual Try-On',
  description: 'See how clothes look on you with AI-powered virtual try-on',
};

export default function TryOnLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return children;
}
