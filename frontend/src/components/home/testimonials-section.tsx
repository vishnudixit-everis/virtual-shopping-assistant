'use client';

import { motion } from 'framer-motion';
import { Star, Quote } from 'lucide-react';

const testimonials = [
  {
    name: 'Sarah Mitchell',
    role: 'Fashion Blogger',
    avatar: '👩‍💼',
    rating: 5,
    text: 'StyleAI has completely changed how I shop online. The virtual try-on is incredibly accurate - I haven\'t had a single return since I started using it!',
  },
  {
    name: 'Michael Chen',
    role: 'Software Engineer',
    avatar: '👨‍💻',
    rating: 5,
    text: 'As someone who hates shopping, this AI stylist is a game-changer. It understands my style and suggests outfits I actually love wearing.',
  },
  {
    name: 'Emily Rodriguez',
    role: 'Marketing Manager',
    avatar: '👩‍🦰',
    rating: 5,
    text: 'The outfit builder feature saved me so much time. I can plan my entire week\'s wardrobe in minutes. Absolutely brilliant!',
  },
  {
    name: 'David Park',
    role: 'Entrepreneur',
    avatar: '👨‍💼',
    rating: 5,
    text: 'Finally, an app that understands my body type. The size recommendations are spot-on, and the visual search helps me find exactly what I\'m looking for.',
  },
];

export function TestimonialsSection() {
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
            Loved by Fashion Enthusiasts
          </h2>
          <p className="mt-4 text-lg text-gray-600 dark:text-gray-400">
            See what our users say about their experience with StyleAI
          </p>
        </motion.div>

        <div className="mt-16 grid sm:grid-cols-2 gap-8">
          {testimonials.map((testimonial, index) => (
            <motion.div
              key={testimonial.name}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ duration: 0.5, delay: index * 0.1 }}
              className="relative bg-gray-50 dark:bg-gray-900 rounded-2xl p-8"
            >
              {/* Quote Icon */}
              <Quote className="absolute top-6 right-6 h-10 w-10 text-primary-200 dark:text-primary-900/50" />
              
              {/* Rating */}
              <div className="flex gap-1 mb-4">
                {Array.from({ length: testimonial.rating }).map((_, i) => (
                  <Star key={i} className="h-5 w-5 fill-amber-400 text-amber-400" />
                ))}
              </div>

              {/* Text */}
              <p className="text-gray-700 dark:text-gray-300 mb-6 relative z-10">
                "{testimonial.text}"
              </p>

              {/* Author */}
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center text-2xl">
                  {testimonial.avatar}
                </div>
                <div>
                  <p className="font-semibold text-gray-900 dark:text-white">
                    {testimonial.name}
                  </p>
                  <p className="text-sm text-gray-500 dark:text-gray-400">
                    {testimonial.role}
                  </p>
                </div>
              </div>
            </motion.div>
          ))}
        </div>

        {/* Trust Badges */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ delay: 0.4 }}
          className="mt-16 flex flex-wrap justify-center items-center gap-8 text-gray-400 dark:text-gray-600"
        >
          <p className="text-sm">Trusted by users worldwide</p>
          <div className="flex items-center gap-1">
            <Star className="h-5 w-5 fill-amber-400 text-amber-400" />
            <span className="font-semibold text-gray-900 dark:text-white">4.9</span>
            <span className="text-sm">on App Store</span>
          </div>
          <div className="flex items-center gap-1">
            <Star className="h-5 w-5 fill-amber-400 text-amber-400" />
            <span className="font-semibold text-gray-900 dark:text-white">4.8</span>
            <span className="text-sm">on Google Play</span>
          </div>
        </motion.div>
      </div>
    </section>
  );
}
