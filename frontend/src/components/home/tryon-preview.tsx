'use client';

import { motion } from 'framer-motion';
import { ArrowRight, Camera, Wand2, ShoppingBag } from 'lucide-react';
import Link from 'next/link';

const steps = [
  {
    step: 1,
    icon: Camera,
    title: 'Upload Your Photo',
    description: 'Take a selfie or upload an existing photo. Our AI ensures your privacy.',
  },
  {
    step: 2,
    icon: Wand2,
    title: 'AI Does the Magic',
    description: 'Our advanced AI analyzes your body and seamlessly overlays the clothing.',
  },
  {
    step: 3,
    icon: ShoppingBag,
    title: 'Shop with Confidence',
    description: 'See exactly how it looks on you before purchasing. No more returns!',
  },
];

export function TryOnPreview() {
  return (
    <section className="py-20 lg:py-32 bg-gradient-to-b from-gray-50 to-white dark:from-gray-900 dark:to-gray-950">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid lg:grid-cols-2 gap-12 lg:gap-20 items-center">
          {/* Preview */}
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.6 }}
            className="relative"
          >
            <div className="relative aspect-[3/4] rounded-2xl overflow-hidden bg-gradient-to-br from-primary-100 to-secondary-100 dark:from-gray-800 dark:to-gray-900 shadow-2xl">
              {/* Before/After Slider Mockup */}
              <div className="absolute inset-0 flex">
                <div className="w-1/2 bg-gray-300 dark:bg-gray-700 flex items-center justify-center border-r-2 border-white dark:border-gray-600">
                  <div className="text-center">
                    <div className="text-4xl mb-2">👤</div>
                    <p className="text-sm text-gray-600 dark:text-gray-400 font-medium">Original</p>
                  </div>
                </div>
                <div className="w-1/2 bg-gradient-to-br from-primary-200 to-secondary-200 dark:from-primary-900/50 dark:to-secondary-900/50 flex items-center justify-center">
                  <div className="text-center">
                    <div className="text-4xl mb-2">👗</div>
                    <p className="text-sm text-primary-600 dark:text-primary-400 font-medium">With Outfit</p>
                  </div>
                </div>
              </div>

              {/* Slider Handle */}
              <div className="absolute left-1/2 top-0 bottom-0 w-1 bg-white dark:bg-gray-300 -translate-x-1/2">
                <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-white dark:bg-gray-200 shadow-lg flex items-center justify-center">
                  <div className="flex gap-0.5">
                    <div className="w-0.5 h-4 bg-gray-400 rounded" />
                    <div className="w-0.5 h-4 bg-gray-400 rounded" />
                  </div>
                </div>
              </div>
            </div>

            {/* Floating Product Card */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: 0.4 }}
              className="absolute -bottom-6 -right-6 bg-white dark:bg-gray-800 rounded-xl shadow-xl p-4 max-w-[250px]"
            >
              <div className="flex gap-4">
                <div className="w-20 h-20 rounded-lg bg-gray-100 dark:bg-gray-700 flex items-center justify-center">
                  <span className="text-3xl">👗</span>
                </div>
                <div>
                  <p className="font-semibold text-gray-900 dark:text-white">Summer Floral Dress</p>
                  <p className="text-sm text-gray-500">$89.99</p>
                  <div className="mt-2 flex gap-1">
                    {['#3B82F6', '#EC4899', '#10B981'].map((color) => (
                      <div
                        key={color}
                        className="w-5 h-5 rounded-full border-2 border-white shadow-sm"
                        style={{ backgroundColor: color }}
                      />
                    ))}
                  </div>
                </div>
              </div>
            </motion.div>
          </motion.div>

          {/* Content */}
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            whileInView={{ opacity: 1, x: 0 }}
            viewport={{ once: true }}
            transition={{ duration: 0.6 }}
          >
            <h2 className="text-3xl sm:text-4xl font-display font-bold text-gray-900 dark:text-white">
              See It On You Before You Buy It
            </h2>
            <p className="mt-4 text-lg text-gray-600 dark:text-gray-400">
              Our virtual try-on technology uses advanced AI to show you exactly 
              how clothes will look on your body. No more guessing, no more returns.
            </p>

            {/* Steps */}
            <div className="mt-10 space-y-8">
              {steps.map((item, index) => (
                <motion.div
                  key={item.step}
                  initial={{ opacity: 0, x: 20 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: 0.2 + index * 0.1 }}
                  className="flex gap-4"
                >
                  <div className="flex-shrink-0 w-12 h-12 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center">
                    <item.icon className="h-6 w-6 text-primary-600 dark:text-primary-400" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-primary-600 dark:text-primary-400">
                        STEP {item.step}
                      </span>
                    </div>
                    <h3 className="font-semibold text-gray-900 dark:text-white">
                      {item.title}
                    </h3>
                    <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                      {item.description}
                    </p>
                  </div>
                </motion.div>
              ))}
            </div>

            <Link
              href="/try-on"
              className="mt-10 btn-primary btn-lg inline-flex items-center gap-2"
            >
              Start Virtual Try-On
              <ArrowRight className="h-5 w-5" />
            </Link>
          </motion.div>
        </div>
      </div>
    </section>
  );
}
