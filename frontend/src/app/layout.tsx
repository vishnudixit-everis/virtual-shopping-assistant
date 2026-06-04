import type { Metadata, Viewport } from 'next';
import { Inter, Playfair_Display } from 'next/font/google';
import './globals.css';
import { Providers } from '@/components/providers';
import { Navbar } from '@/components/layout/navbar';
import { Footer } from '@/components/layout/footer';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

const playfair = Playfair_Display({
  subsets: ['latin'],
  variable: '--font-playfair',
  display: 'swap',
});

export const metadata: Metadata = {
  title: {
    default: 'StyleAI - Virtual Shopping Assistant',
    template: '%s | StyleAI',
  },
  description: 'AI-powered virtual shopping assistant with try-on experiences, personalized recommendations, and intelligent styling advice.',
  keywords: ['virtual try-on', 'AI shopping', 'fashion', 'style assistant', 'personalized recommendations'],
  authors: [{ name: 'StyleAI Team' }],
  creator: 'StyleAI',
  openGraph: {
    type: 'website',
    locale: 'en_US',
    url: 'https://styleai.app',
    title: 'StyleAI - Virtual Shopping Assistant',
    description: 'AI-powered virtual shopping assistant',
    siteName: 'StyleAI',
  },
  twitter: {
    card: 'summary_large_image',
    title: 'StyleAI - Virtual Shopping Assistant',
    description: 'AI-powered virtual shopping assistant',
  },
  robots: {
    index: true,
    follow: true,
  },
};

export const viewport: Viewport = {
  themeColor: [
    { media: '(prefers-color-scheme: light)', color: '#ffffff' },
    { media: '(prefers-color-scheme: dark)', color: '#0a0a0a' },
  ],
  width: 'device-width',
  initialScale: 1,
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={`${inter.variable} ${playfair.variable} font-sans antialiased`}>
        <Providers>
          <div className="flex min-h-screen flex-col">
            <Navbar />
            <main className="flex-1">{children}</main>
            <Footer />
          </div>
        </Providers>
      </body>
    </html>
  );
}
