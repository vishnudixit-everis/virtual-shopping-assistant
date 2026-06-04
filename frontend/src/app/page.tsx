import Link from 'next/link';
import { HeroSection } from '@/components/home/hero-section';
import { FeaturesSection } from '@/components/home/features-section';
import { TryOnPreview } from '@/components/home/tryon-preview';
import { TestimonialsSection } from '@/components/home/testimonials-section';
import { CTASection } from '@/components/home/cta-section';

export default function HomePage() {
  return (
    <>
      <HeroSection />
      <FeaturesSection />
      <TryOnPreview />
      <TestimonialsSection />
      <CTASection />
    </>
  );
}
