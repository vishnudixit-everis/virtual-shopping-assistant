'use client';

import { motion } from 'framer-motion';
import {
  Camera,
  MessageCircle,
  Search,
  Sparkles,
  Palette,
  Zap,
} from 'lucide-react';

const features = [
  {
    icon: Camera,
    title: 'Virtual Try-On',
    description: 'See how clothes look on you in real-time using advanced AI and computer vision technology.',
    color: 'from-purple-500 to-indigo-500',
  },
  {
    icon: MessageCircle,
    title: 'AI Stylist Chat',
    description: 'Get personalized fashion advice from our AI assistant that understands your unique style.',
    color: 'from-pink-500 to-rose-500',
  },
  {
    icon: Search,
    title: 'Visual Search',
    description: 'Upload any fashion image and instantly find similar products in our catalog.',
    color: 'from-blue-500 to-cyan-500',
  },
  {
    icon: Sparkles,
    title: 'Smart Recommendations',
    description: 'Discover curated picks based on your preferences, body type, and current trends.',
    color: 'from-amber-500 to-orange-500',
  },
  {
    icon: Palette,
    title: 'Outfit Builder',
    description: 'Create complete looks with AI-powered suggestions for complementary pieces.',
    color: 'from-green-500 to-emerald-500',
  },
  {
    icon: Zap,
    title: 'Instant Size Guide',
    description: 'Never order the wrong size again with AI-powered body measurements and size predictions.',
    color: 'from-violet-500 to-purple-500',
  },
];

export function FeaturesSection() {
  return (
    <section className="py-20 lg:py-32 bg-white dark:bg-gray-950">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.6 }}
          className="text-center max-w-3xl mx-auto"
        >
          <h2 className="text-3xl sm:text-4xl font-display font-bold text-gray-900 dark:text-white">
            Everything You Need for{' '}
            <span className="text-gradient">Smart Shopping</span>
          </h2>
          <p className="mt-4 text-lg text-gray-600 dark:text-gray-400">
            Powered by cutting-edge AI, our platform transforms how you discover, 
            try, and buy fashion.
          </p>
        </motion.div>

        <div className="mt-16 grid sm:grid-cols-2 lg:grid-cols-3 gap-8">
          {features.map((feature, index) => (
            <motion.div
              key={feature.title}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              className="group relative bg-gray-50 dark:bg-gray-900 rounded-2xl p-8 hover:shadow-xl hover:shadow-gray-200/50 dark:hover:shadow-gray-900/50 transition-all duration-300"
            >
              <div className={`inline-flex items-center justify-center w-14 h-14 rounded-xl bg-gradient-to-br ${feature.color} mb-6`}>
                <feature.icon className="h-7 w-7 text-white" />
              </div>
              
              <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-3">
                {feature.title}
              </h3>
              
              <p className="text-gray-600 dark:text-gray-400">
                {feature.description}
              </p>

              {/* Hover gradient */}
              <div className="absolute inset-0 rounded-2xl bg-gradient-to-br opacity-0 group-hover:opacity-5 transition-opacity duration-300 pointer-events-none" 
                style={{ backgroundImage: `linear-gradient(to bottom right, var(--tw-gradient-stops))` }} />
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
