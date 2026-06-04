'use client';

import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Camera,
  Upload,
  Sparkles,
  RefreshCw,
  Download,
  Share2,
  Heart,
  ChevronLeft,
  ChevronRight,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Check,
  X,
  Wand2,
  ShoppingBag,
} from 'lucide-react';
import { cn } from '@/lib/utils';

// Mock products for demo
const mockProducts = [
  {
    id: 1,
    name: 'Summer Floral Dress',
    price: 89.99,
    category: 'Dresses',
    colors: ['#3B82F6', '#EC4899', '#10B981'],
    sizes: ['XS', 'S', 'M', 'L', 'XL'],
  },
  {
    id: 2,
    name: 'Classic Denim Jacket',
    price: 129.99,
    category: 'Jackets',
    colors: ['#1E40AF', '#374151', '#000000'],
    sizes: ['S', 'M', 'L', 'XL'],
  },
  {
    id: 3,
    name: 'Elegant Blazer',
    price: 159.99,
    category: 'Blazers',
    colors: ['#000000', '#1E3A5F', '#4B2C20'],
    sizes: ['S', 'M', 'L', 'XL'],
  },
];

export default function TryOnPage() {
  const [userImage, setUserImage] = useState<string | null>(null);
  const [selectedProduct, setSelectedProduct] = useState(mockProducts[0]);
  const [selectedColor, setSelectedColor] = useState(mockProducts[0].colors[0]);
  const [selectedSize, setSelectedSize] = useState('M');
  const [isProcessing, setIsProcessing] = useState(false);
  const [tryOnResult, setTryOnResult] = useState<string | null>(null);
  const [step, setStep] = useState<'upload' | 'select' | 'result'>('upload');

  const onDrop = useCallback((acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = () => {
        setUserImage(reader.result as string);
        setStep('select');
      };
      reader.readAsDataURL(file);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.jpeg', '.jpg', '.png', '.webp'],
    },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
  });

  const handleTryOn = async () => {
    setIsProcessing(true);
    // Simulate API call
    await new Promise((resolve) => setTimeout(resolve, 3000));
    setTryOnResult(userImage); // In production, this would be the processed image
    setIsProcessing(false);
    setStep('result');
  };

  const resetTryOn = () => {
    setUserImage(null);
    setTryOnResult(null);
    setStep('upload');
  };

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-950">
      {/* Header */}
      <div className="bg-white dark:bg-gray-900 border-b border-gray-200 dark:border-gray-800">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-display font-bold text-gray-900 dark:text-white">
                Virtual Try-On Studio
              </h1>
              <p className="text-gray-600 dark:text-gray-400 mt-1">
                See how clothes look on you before buying
              </p>
            </div>
            <div className="flex items-center gap-4">
              <button
                onClick={resetTryOn}
                className="btn-outline btn-sm flex items-center gap-2"
              >
                <RotateCcw className="h-4 w-4" />
                Start Over
              </button>
            </div>
          </div>

          {/* Progress Steps */}
          <div className="mt-6 flex items-center gap-4">
            {['Upload Photo', 'Select Product', 'View Result'].map(
              (label, index) => {
                const stepName = ['upload', 'select', 'result'][index];
                const isActive = step === stepName;
                const isCompleted =
                  (step === 'select' && index === 0) ||
                  (step === 'result' && index <= 1);

                return (
                  <div key={label} className="flex items-center gap-2">
                    <div
                      className={cn(
                        'w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium',
                        isCompleted
                          ? 'bg-green-500 text-white'
                          : isActive
                          ? 'bg-primary-600 text-white'
                          : 'bg-gray-200 dark:bg-gray-700 text-gray-500'
                      )}
                    >
                      {isCompleted ? <Check className="h-4 w-4" /> : index + 1}
                    </div>
                    <span
                      className={cn(
                        'text-sm font-medium',
                        isActive
                          ? 'text-primary-600 dark:text-primary-400'
                          : 'text-gray-500'
                      )}
                    >
                      {label}
                    </span>
                    {index < 2 && (
                      <div className="w-8 h-px bg-gray-300 dark:bg-gray-700 ml-2" />
                    )}
                  </div>
                );
              }
            )}
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid lg:grid-cols-3 gap-8">
          {/* Left Panel - Image Upload/Preview */}
          <div className="lg:col-span-2">
            <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-sm border border-gray-200 dark:border-gray-800 overflow-hidden">
              <AnimatePresence mode="wait">
                {step === 'upload' && (
                  <motion.div
                    key="upload"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="p-8"
                  >
                    <div
                      {...getRootProps()}
                      className={cn(
                        'border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors',
                        isDragActive
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                          : 'border-gray-300 dark:border-gray-700 hover:border-primary-400'
                      )}
                    >
                      <input {...getInputProps()} />
                      <div className="mx-auto w-16 h-16 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center mb-4">
                        <Upload className="h-8 w-8 text-primary-600 dark:text-primary-400" />
                      </div>
                      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                        Upload Your Photo
                      </h3>
                      <p className="text-gray-600 dark:text-gray-400 mb-4">
                        Drag and drop or click to upload
                      </p>
                      <p className="text-sm text-gray-500">
                        Supports: JPG, PNG, WEBP (Max 10MB)
                      </p>
                    </div>

                    <div className="mt-6 p-4 bg-blue-50 dark:bg-blue-900/20 rounded-xl">
                      <h4 className="font-medium text-blue-900 dark:text-blue-100 mb-2">
                        📸 Tips for best results:
                      </h4>
                      <ul className="text-sm text-blue-800 dark:text-blue-200 space-y-1">
                        <li>• Use a full-body photo with good lighting</li>
                        <li>• Stand straight facing the camera</li>
                        <li>• Wear fitted clothing for accurate sizing</li>
                        <li>• Use a plain background if possible</li>
                      </ul>
                    </div>
                  </motion.div>
                )}

                {(step === 'select' || step === 'result') && (
                  <motion.div
                    key="preview"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="aspect-[3/4] relative"
                  >
                    {/* Image Preview */}
                    <div className="absolute inset-0 flex items-center justify-center bg-gray-100 dark:bg-gray-800">
                      {tryOnResult ? (
                        <div className="text-center">
                          <div className="text-6xl mb-4">✨</div>
                          <p className="text-lg font-medium text-gray-900 dark:text-white">
                            Try-On Complete!
                          </p>
                          <p className="text-gray-500">
                            Result image would appear here
                          </p>
                        </div>
                      ) : userImage ? (
                        <div className="text-center">
                          <div className="text-6xl mb-4">👤</div>
                          <p className="text-lg font-medium text-gray-900 dark:text-white">
                            Your Photo
                          </p>
                        </div>
                      ) : null}
                    </div>

                    {/* Processing Overlay */}
                    {isProcessing && (
                      <div className="absolute inset-0 bg-black/50 flex items-center justify-center">
                        <div className="text-center text-white">
                          <div className="w-16 h-16 border-4 border-white border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                          <p className="font-medium">Processing your try-on...</p>
                          <p className="text-sm text-white/70">
                            AI magic in progress
                          </p>
                        </div>
                      </div>
                    )}

                    {/* Action Buttons */}
                    {step === 'result' && !isProcessing && (
                      <div className="absolute bottom-4 left-1/2 -translate-x-1/2 flex items-center gap-2">
                        <button className="p-3 bg-white dark:bg-gray-800 rounded-full shadow-lg hover:bg-gray-50 dark:hover:bg-gray-700">
                          <Download className="h-5 w-5" />
                        </button>
                        <button className="p-3 bg-white dark:bg-gray-800 rounded-full shadow-lg hover:bg-gray-50 dark:hover:bg-gray-700">
                          <Share2 className="h-5 w-5" />
                        </button>
                        <button className="p-3 bg-white dark:bg-gray-800 rounded-full shadow-lg hover:bg-gray-50 dark:hover:bg-gray-700">
                          <Heart className="h-5 w-5" />
                        </button>
                      </div>
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </div>

          {/* Right Panel - Product Selection */}
          <div className="space-y-6">
            {/* Selected Product */}
            <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-sm border border-gray-200 dark:border-gray-800 p-6">
              <h3 className="font-semibold text-gray-900 dark:text-white mb-4">
                Selected Product
              </h3>
              
              <div className="flex gap-4">
                <div className="w-24 h-24 rounded-lg bg-gray-100 dark:bg-gray-800 flex items-center justify-center text-4xl">
                  👗
                </div>
                <div className="flex-1">
                  <h4 className="font-medium text-gray-900 dark:text-white">
                    {selectedProduct.name}
                  </h4>
                  <p className="text-primary-600 font-semibold">
                    ${selectedProduct.price}
                  </p>
                  <p className="text-sm text-gray-500">{selectedProduct.category}</p>
                </div>
              </div>

              {/* Color Selection */}
              <div className="mt-6">
                <label className="label">Color</label>
                <div className="flex gap-2">
                  {selectedProduct.colors.map((color) => (
                    <button
                      key={color}
                      onClick={() => setSelectedColor(color)}
                      className={cn(
                        'w-8 h-8 rounded-full border-2 transition-all',
                        selectedColor === color
                          ? 'border-primary-500 scale-110'
                          : 'border-transparent'
                      )}
                      style={{ backgroundColor: color }}
                    />
                  ))}
                </div>
              </div>

              {/* Size Selection */}
              <div className="mt-4">
                <label className="label">Size</label>
                <div className="flex gap-2">
                  {selectedProduct.sizes.map((size) => (
                    <button
                      key={size}
                      onClick={() => setSelectedSize(size)}
                      className={cn(
                        'w-10 h-10 rounded-lg border text-sm font-medium transition-all',
                        selectedSize === size
                          ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/30 text-primary-600'
                          : 'border-gray-300 dark:border-gray-700 hover:border-primary-300'
                      )}
                    >
                      {size}
                    </button>
                  ))}
                </div>
              </div>

              {/* AI Size Recommendation */}
              {userImage && (
                <div className="mt-4 p-3 bg-green-50 dark:bg-green-900/20 rounded-lg border border-green-200 dark:border-green-800">
                  <div className="flex items-center gap-2 text-green-700 dark:text-green-300">
                    <Sparkles className="h-4 w-4" />
                    <span className="text-sm font-medium">AI Recommends: Size M</span>
                  </div>
                  <p className="text-xs text-green-600 dark:text-green-400 mt-1">
                    Based on your body analysis
                  </p>
                </div>
              )}
            </div>

            {/* Try On Button */}
            {step === 'select' && (
              <button
                onClick={handleTryOn}
                disabled={isProcessing}
                className="w-full btn-primary btn-lg flex items-center justify-center gap-2"
              >
                <Wand2 className="h-5 w-5" />
                Try It On
              </button>
            )}

            {/* Add to Cart */}
            {step === 'result' && (
              <div className="space-y-3">
                <button className="w-full btn-primary btn-lg flex items-center justify-center gap-2">
                  <ShoppingBag className="h-5 w-5" />
                  Add to Cart - ${selectedProduct.price}
                </button>
                <button
                  onClick={() => setStep('select')}
                  className="w-full btn-outline btn-lg"
                >
                  Try Another Product
                </button>
              </div>
            )}

            {/* Product Grid */}
            <div className="bg-white dark:bg-gray-900 rounded-2xl shadow-sm border border-gray-200 dark:border-gray-800 p-6">
              <h3 className="font-semibold text-gray-900 dark:text-white mb-4">
                More Products
              </h3>
              <div className="grid grid-cols-3 gap-3">
                {mockProducts.map((product) => (
                  <button
                    key={product.id}
                    onClick={() => {
                      setSelectedProduct(product);
                      setSelectedColor(product.colors[0]);
                    }}
                    className={cn(
                      'aspect-square rounded-lg bg-gray-100 dark:bg-gray-800 flex items-center justify-center text-2xl border-2 transition-all',
                      selectedProduct.id === product.id
                        ? 'border-primary-500'
                        : 'border-transparent hover:border-gray-300'
                    )}
                  >
                    {product.category === 'Dresses'
                      ? '👗'
                      : product.category === 'Jackets'
                      ? '🧥'
                      : '🧥'}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
